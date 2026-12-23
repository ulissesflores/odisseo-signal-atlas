"""The generated text states measured signals and nothing else."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from odisseo_signal_atlas.config import DEFAULT_EXCLUDED_REPOS
from odisseo_signal_atlas.exporters import write_markdown
from odisseo_signal_atlas.models import RepoRecord
from odisseo_signal_atlas.ranker import rank_repo

PRAISE = ("frontier", "disrupt", "less obvious", "hidden", "gem", "underexposed", "strong")


def _record(slug: str, *, stars: int, description: str, pushed_days_ago: int = 1) -> RepoRecord:
    return RepoRecord(
        repo_url=f"https://github.com/{slug}",
        repo_slug=slug,
        stars=stars,
        primary_language="C",
        description=description,
        topics=[],
        html_url=f"https://github.com/{slug}",
        updated_at=None,
        pushed_at=datetime.now(UTC) - timedelta(days=pushed_days_ago),
        source_languages=["en"],
        matched_topics=[],
        source_tweets=[],
    )


def test_a_famous_repository_gets_no_praise_in_the_report(tmp_path: Path) -> None:
    repo = rank_repo(
        _record("torvalds/linux", stars=200_000, description="Linux kernel source tree"), set()
    )
    text = write_markdown(tmp_path / "r.md", [repo], "https://ulissesflores.com").read_text(
        encoding="utf-8"
    )

    assert "**Signals:** more than 20,000 stars; pushed in the last 90 days" in text
    assert not [word for word in PRAISE if word in text.lower()]


def test_a_repository_without_signals_says_so() -> None:
    repo = rank_repo(_record("acme/x", stars=0, description="", pushed_days_ago=200), set())

    assert repo.rationale == "none matched"


@pytest.mark.parametrize("word", ["orchestration", "orchestrator"])
def test_orchestration_words_count_as_agent_keywords(word: str) -> None:
    repo = rank_repo(_record("acme/x", stars=0, description=f"A {word} tool"), set())

    assert "keywords in the repository or search topics: agents" in repo.rationale


def test_exclusion_ignores_letter_case() -> None:
    repo = _record("composiohq/Awesome-Claude-Skills", stars=10, description="")

    assert rank_repo(repo, DEFAULT_EXCLUDED_REPOS).score < 0


def test_the_report_names_the_tool_and_not_a_person_as_its_generator(tmp_path: Path) -> None:
    text = write_markdown(tmp_path / "r.md", [], "https://ulissesflores.com").read_text(
        encoding="utf-8"
    )

    assert "Generated with [Odisseo Signal Atlas](https://ulissesflores.com)." in text
    assert "Ulisses Flores" not in text
