"""X recent search only covers the last seven days."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from odisseo_signal_atlas.config import load_settings
from odisseo_signal_atlas.x_client import XClient

RECENT = "https://api.x.com/2/tweets/search/recent"
ALL = "https://api.x.com/2/tweets/search/all"
ROOT = Path(__file__).resolve().parents[1]


def _settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, endpoint: str):
    monkeypatch.setenv("ODISSEO_X_SEARCH_ENDPOINT", endpoint)
    monkeypatch.setenv("ODISSEO_X_LOOKBACK_DAYS", "10")
    monkeypatch.setenv("ODISSEO_X_MAX_BACKFILL_DAYS", "30")
    return load_settings(tmp_path, require_x_bearer=False)


def test_settings_cap_recent_search_at_seven_days(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = _settings(tmp_path, monkeypatch, RECENT)

    assert (settings.x_lookback_days, settings.x_max_backfill_days) == (7, 7)


def test_settings_leave_other_endpoints_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = _settings(tmp_path, monkeypatch, ALL)

    assert (settings.x_lookback_days, settings.x_max_backfill_days) == (10, 30)


def _capture(monkeypatch: pytest.MonkeyPatch, endpoint: str, start: datetime, end: datetime):
    client = XClient("token", endpoint)
    sent: list[dict] = []
    monkeypatch.setattr(client, "_request", lambda params: sent.append(params) or {})
    client.search("q", start_time=start, end_time=end)
    client.close()
    return sent


def test_a_window_that_crosses_the_limit_is_trimmed(monkeypatch: pytest.MonkeyPatch) -> None:
    now = datetime.now(UTC)
    start = now - timedelta(days=7, hours=1)
    sent = _capture(monkeypatch, RECENT, start, now - timedelta(days=6))

    assert datetime.fromisoformat(sent[0]["start_time"]) > now - timedelta(days=7)


def test_a_window_past_the_limit_is_not_requested(monkeypatch: pytest.MonkeyPatch) -> None:
    now = datetime.now(UTC)
    window = (now - timedelta(days=9), now - timedelta(days=8))

    assert _capture(monkeypatch, RECENT, *window) == []
    assert len(_capture(monkeypatch, ALL, *window)) == 1


@pytest.mark.parametrize("name", [".env.example", ".env.local.example", ".env.production.example"])
def test_example_files_stay_within_the_limit(name: str) -> None:
    values = dict(
        line.split("=", 1)
        for line in (ROOT / name).read_text(encoding="utf-8").splitlines()
        if "=" in line
    )

    assert int(values["ODISSEO_X_LOOKBACK_DAYS"]) <= 7
    assert int(values["ODISSEO_X_MAX_BACKFILL_DAYS"]) <= 7
