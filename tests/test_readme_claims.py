"""The README numbers match the code."""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from odisseo_signal_atlas.config import DEFAULT_LANGUAGES
from odisseo_signal_atlas.models import RepoRecord, TweetHit
from odisseo_signal_atlas.query_builder import build_queries
from odisseo_signal_atlas.ranker import rank_repo
from odisseo_signal_atlas.x_client import RECENT_SEARCH_DAYS

README = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")


def test_readme_language_list_matches_the_default_matrix() -> None:
    line = next(row for row in README.splitlines() if row.startswith("The default matrix has"))

    assert f"has {len(DEFAULT_LANGUAGES)} languages" in line
    assert f"queries in {len(DEFAULT_LANGUAGES)} languages" in README
    assert not [language.label for language in DEFAULT_LANGUAGES if language.label not in line]


def test_every_query_requires_a_claude_or_mcp_term_and_a_github_link() -> None:
    for language in DEFAULT_LANGUAGES:
        assert all("Claude" in term or "MCP" in term for term in language.seed_terms)
    for query in build_queries(DEFAULT_LANGUAGES, lookback_days=1):
        seeds = " OR ".join(f'"{term}"' for term in query.language.seed_terms)
        assert query.query.startswith(f'({seeds}) (github.com OR "github.com/") ("')


def test_readme_names_the_languages_that_reuse_the_english_terms() -> None:
    english = DEFAULT_LANGUAGES[0].seed_terms
    same = [item.label for item in DEFAULT_LANGUAGES[1:] if item.seed_terms == english]

    assert f"{', '.join(same[:-1])} and {same[-1]} use the English" in README


def test_readme_states_the_search_limit() -> None:
    assert f"The search goes back {RECENT_SEARCH_DAYS} days at most" in README


def test_readme_score_table_matches_the_ranker() -> None:
    def score(**changes: object) -> float:
        fields: dict[str, Any] = {
            "repo_url": "u", "repo_slug": "acme/x", "stars": 0, "primary_language": None,
            "description": "", "topics": [], "html_url": "u", "updated_at": None,
            "pushed_at": None, "source_languages": [], "matched_topics": [], "source_tweets": [],
        }
        return rank_repo(RepoRecord(**{**fields, **changes}), set()).score

    now = datetime.now(UTC)
    post = TweetHit("1", "t", None, None, {})
    measured = {
        "Between 5 and 2,000 stars": score(stars=100) - 1,
        "Last push within 90 days": score(pushed_at=now),
        "Found in searches in two or more languages": score(source_languages=["en", "pt"]),
        "Linked in three or more posts": score(source_tweets=[post] * 3),
        "Last push more than 730 days ago": score(pushed_at=now - timedelta(days=800)),
        "More than 20,000 stars": score(stars=20_001) - 30,
    }
    for label, points in measured.items():
        assert f"| {label} | {points:+.0f} |" in README
    assert (score(stars=2_500), score(stars=20_000)) == (25, 30)
    group = "Each keyword group matched (memory, agents, protocols, voice and retrieval)"
    for word in ("memory", "agents", "mcp", "voice", "rag"):
        assert f"| {group} | {score(description=word):+.0f} |" in README
