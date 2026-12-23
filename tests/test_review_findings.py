"""Cases in which a run gave wrong or lost results."""

import json
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from pathlib import Path
from typing import Any

import httpx
import pytest

from odisseo_signal_atlas import cli
from odisseo_signal_atlas.config import (
    DEFAULT_EXCLUDED_REPOS,
    DEFAULT_LANGUAGES,
    Settings,
    load_settings,
)
from odisseo_signal_atlas.exceptions import RemoteAPIError
from odisseo_signal_atlas.models import RepoRecord
from odisseo_signal_atlas.normalizers import canonicalize_repo_url
from odisseo_signal_atlas.pipeline import OdisseoSignalAtlasPipeline
from odisseo_signal_atlas.query_builder import build_queries
from odisseo_signal_atlas.ranker import rank_repo
from odisseo_signal_atlas.repo_inspector import RepoInspector


@pytest.fixture
def settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("ODISSEO_X_BEARER_TOKEN", "token")
    loaded = load_settings(tmp_path)
    loaded.x_min_request_interval_seconds = 0
    loaded.search_languages = loaded.search_languages[:1]
    return loaded


def _payload(slug: str) -> dict[str, Any]:
    return {"html_url": f"https://github.com/{slug}", "stargazers_count": 50, "language": "C"}


def _pipeline(settings: Settings, urls: list[str], sent: list[dict]) -> OdisseoSignalAtlasPipeline:
    pipeline = OdisseoSignalAtlasPipeline(settings)
    tweets = [
        {"id": str(index), "text": "t", "entities": {"urls": [{"expanded_url": url}]}}
        for index, url in enumerate(urls)
    ]
    pipeline.x_client._request = lambda params: sent.append(params) or {"data": tweets}
    pipeline.github_client.fetch_repo = lambda owner, repo: _payload(f"{owner}/{repo}")
    return pipeline


@pytest.mark.parametrize("hour", [0, 11, 12, 17])
def test_backfill_leaves_no_hour_unsearched(hour: int) -> None:
    now = datetime(2026, 3, 19, hour, 20, tzinfo=UTC)
    windows = {
        (query.start_time, query.end_time)
        for days in (0, 2, 4)
        for query in build_queries(
            DEFAULT_LANGUAGES[:1],
            now=now - timedelta(days=days),
            lookback_days=2,
            allow_live_window=days == 0,
        )
    }

    for (_, previous_end), (start, _) in pairwise(sorted(windows)):
        assert start == previous_end
    assert max(windows)[1] - min(windows)[0] == timedelta(days=6)


def test_two_spellings_in_one_run_give_one_entry(settings: Settings) -> None:
    urls = ["https://github.com/Acme/Tool", "https://github.com/acme/tool"]
    report = _pipeline(settings, urls, []).run(target_repos=5)

    assert (report.total_candidates, report.total_ranked) == (1, 1)


def test_smoke_does_not_mark_windows_as_searched_for_a_full_run(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    full_history = settings.query_history_file
    monkeypatch.setattr(cli, "load_settings", lambda _root: settings)
    monkeypatch.setattr(
        cli, "OdisseoSignalAtlasPipeline", lambda given: _pipeline(given, [], [])
    )
    cli._run_smoke(cli._build_parser().parse_args(["smoke", "--languages", "en"]))

    assert not full_history.exists()


def test_a_failed_lookup_keeps_its_previous_entry_and_a_deleted_repository_does_not(
    settings: Settings,
) -> None:
    def fetch(owner: str, repo: str) -> dict[str, Any]:
        if repo == "refused":
            raise httpx.ConnectError("no answer")
        if repo == "deleted":
            raise RemoteAPIError("GitHub repository not found")
        return _payload(f"{owner}/{repo}")

    settings.cache_dir.mkdir(parents=True)
    ranked = settings.cache_dir / "ranked.json"
    previous = [{"repo_slug": "Acme/Refused", "score": 90}, {"repo_slug": "acme/deleted"}]
    ranked.write_text(json.dumps(previous), encoding="utf-8")
    urls = [f"https://github.com/acme/{name}" for name in ("refused", "deleted", "fine")]
    pipeline = _pipeline(settings, urls, [])
    pipeline.github_client.fetch_repo = fetch
    pipeline.run(target_repos=5)

    entries = json.loads(ranked.read_text(encoding="utf-8"))
    assert [entry["repo_slug"] for entry in entries] == ["Acme/Refused", "acme/fine"]
    assert "1 GitHub lookups failed" in settings.output_file.read_text(encoding="utf-8")


def test_inspect_next_advances_over_two_spellings_in_an_old_cache(settings: Settings) -> None:
    settings.cache_dir.mkdir(parents=True)
    slugs = ["Acme/Tool", "acme/tool", "acme/other"]
    (settings.cache_dir / "ranked.json").write_text(
        json.dumps([{"repo_slug": slug} for slug in slugs]), encoding="utf-8"
    )
    inspector = RepoInspector(settings)
    inspector.github_client.fetch_repo = lambda owner, repo: _payload(f"{owner}/{repo}")
    inspector.github_client.fetch_readme = lambda owner, repo: None
    inspector.github_client.fetch_languages = lambda owner, repo: {}

    assert [inspector.inspect_next().repo_slug for _ in range(2)] == ["Acme/Tool", "acme/other"]


def test_inspection_ignores_letter_case(settings: Settings) -> None:
    settings.cache_dir.mkdir(parents=True)
    (settings.cache_dir / "ranked.json").write_text(
        json.dumps([{"repo_slug": "Acme/Tool", "source_languages": ["en", "pt"]}]),
        encoding="utf-8",
    )
    inspector = RepoInspector(settings)
    inspector.github_client.fetch_repo = lambda owner, repo: _payload(f"{owner}/{repo}")
    inspector.github_client.fetch_readme = lambda owner, repo: None
    inspector.github_client.fetch_languages = lambda owner, repo: {}

    report = inspector.inspect_repo("acme/TOOL")

    assert (report.source_cache, report.remaining_candidates) == ("ranked", 0)


def test_search_topics_do_not_count_as_repository_keywords() -> None:
    def record(slug: str, url: str) -> RepoRecord:
        return RepoRecord(
            url, slug, 10, None, "Linux kernel", [], url, None,
            datetime.now(UTC) - timedelta(days=1), ["en"], ["memory", "agents"], [],
        )

    assert "keywords" not in rank_repo(record("a/b", "https://github.com/a/b"), set()).rationale
    renamed = record("old/name", "https://github.com/anthropics/skills")
    assert rank_repo(renamed, DEFAULT_EXCLUDED_REPOS).score < 0


@pytest.mark.parametrize("path", ["user-attachments/assets/1", "apps/claude"])
def test_github_pages_that_are_not_repositories_are_ignored(path: str) -> None:
    assert canonicalize_repo_url(f"https://github.com/{path}") is None
