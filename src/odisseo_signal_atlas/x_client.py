"""X API client for repository discovery."""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime, timedelta

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from .exceptions import RateLimitError, RemoteAPIError
from .models import TweetHit

LOGGER = logging.getLogger(__name__)

# https://docs.x.com/x-api/posts/search-recent-posts: posts from the last 7 days.
RECENT_SEARCH_DAYS = 7
_WINDOW_MARGIN = timedelta(minutes=1)


def is_recent_search(endpoint: str) -> bool:
    """Tell whether the endpoint is X recent search, which has the 7-day limit."""

    return endpoint.rstrip("/").endswith("/search/recent")


class XClient:
    """Thin client around the X recent search API."""

    def __init__(
        self,
        bearer_token: str,
        endpoint: str,
        timeout: float = 30.0,
        min_request_interval_seconds: float = 0.0,
    ) -> None:
        self.endpoint = endpoint
        self.min_request_interval_seconds = max(0.0, min_request_interval_seconds)
        self._last_request_at_monotonic: float | None = None
        self.http = httpx.Client(
            timeout=timeout,
            headers={
                "Authorization": f"Bearer {bearer_token}",
                "User-Agent": "odisseo-signal-atlas/0.1",
            },
        )

    def close(self) -> None:
        """Close the underlying HTTP client."""

        self.http.close()

    @retry(
        stop=stop_after_attempt(4),
        wait=wait_exponential(multiplier=1, min=1, max=20),
        retry=retry_if_exception_type(httpx.HTTPError),
        reraise=True,
    )
    def _request(self, params: dict[str, str | int]) -> dict:
        self._wait_for_request_slot()
        response = self.http.get(self.endpoint, params=params)
        self._last_request_at_monotonic = time.monotonic()
        if response.status_code in {401, 403}:
            raise RemoteAPIError(f"X API authentication failed: {response.text[:300]}")
        if response.status_code == 429:
            raise _build_rate_limit_error(response)
        response.raise_for_status()
        return response.json()

    def search(
        self,
        query: str,
        max_results_per_page: int = 100,
        max_pages: int = 5,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> list[TweetHit]:
        """Search X and normalize returned tweets into ``TweetHit`` objects."""

        if is_recent_search(self.endpoint):
            oldest = datetime.now(UTC) - timedelta(days=RECENT_SEARCH_DAYS) + _WINDOW_MARGIN
            if end_time and end_time <= oldest:
                LOGGER.warning("window older than recent search covers; not requested")
                return []
            if start_time and start_time < oldest:
                start_time = oldest

        collected: list[TweetHit] = []
        next_token: str | None = None

        for _ in range(max_pages):
            params: dict[str, str | int] = {
                "query": query,
                "max_results": max(10, min(max_results_per_page, 100)),
                "tweet.fields": "created_at,lang,public_metrics,entities",
                "expansions": "author_id",
                "user.fields": "username",
            }
            if start_time:
                params["start_time"] = _format_x_datetime(start_time)
            if end_time:
                params["end_time"] = _format_x_datetime(end_time)
            if next_token:
                params["next_token"] = next_token

            payload = self._request(params)
            includes = payload.get("includes", {})
            users = {user["id"]: user for user in includes.get("users", [])}

            for tweet in payload.get("data", []):
                entities = tweet.get("entities", {})
                urls = [
                    item.get("expanded_url") or item.get("url")
                    for item in entities.get("urls", [])
                ]
                author = users.get(tweet.get("author_id"), {})
                collected.append(
                    TweetHit(
                        tweet_id=tweet["id"],
                        text=tweet.get("text", ""),
                        lang=tweet.get("lang"),
                        created_at=_parse_datetime(tweet.get("created_at")),
                        public_metrics=tweet.get("public_metrics", {}),
                        author_username=author.get("username"),
                        expanded_urls=[url for url in urls if url],
                        matched_query=query,
                    )
                )

            next_token = payload.get("meta", {}).get("next_token")
            if not next_token:
                break

        return collected

    def _wait_for_request_slot(self) -> None:
        """Throttle request cadence to reduce avoidable API pressure."""

        if self.min_request_interval_seconds <= 0 or self._last_request_at_monotonic is None:
            return
        elapsed = time.monotonic() - self._last_request_at_monotonic
        remaining = self.min_request_interval_seconds - elapsed
        if remaining > 0:
            time.sleep(remaining)


def _parse_datetime(value: str | None) -> datetime | None:
    """Parse ISO datetimes returned by remote APIs."""

    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _format_x_datetime(value: datetime) -> str:
    """Serialize datetimes in the format expected by the X API."""

    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _build_rate_limit_error(response: httpx.Response) -> RateLimitError:
    """Build a structured rate-limit exception from X response headers."""

    retry_after_seconds = 60
    reset_at: datetime | None = None

    retry_after_header = response.headers.get("retry-after")
    if retry_after_header and retry_after_header.isdigit():
        retry_after_seconds = max(1, int(retry_after_header))

    reset_header = response.headers.get("x-rate-limit-reset")
    if reset_header and reset_header.isdigit():
        reset_at = datetime.fromtimestamp(int(reset_header), UTC)
        retry_after_seconds = max(
            retry_after_seconds,
            int((reset_at - datetime.now(UTC)).total_seconds()) + 1,
        )

    return RateLimitError(
        "X API rate limit exceeded.",
        retry_after_seconds=retry_after_seconds,
        reset_at=reset_at,
    )
