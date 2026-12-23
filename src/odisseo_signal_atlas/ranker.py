"""Repository scoring and the list of signals behind each score."""

from __future__ import annotations

import re
from datetime import UTC, datetime

from .models import RepoRecord

KEYWORD_BUCKETS = {
    "memory": {
        "memory",
        "memo",
        "vector",
        "context",
        "recall",
        "memoria",
        "メモリ",
        "记忆",
        "메모리",
    },
    "agents": {"agent", "agents", "orchestration", "orchestrator", "swarm", "crew", "multi-agent"},
    "protocols": {"mcp", "hook", "hooks", "protocol", "toon", "p2p", "gossip"},
    "voice_rag": {"voice", "speech", "audio", "rag", "retrieval", "whisper"},
}


def rank_repo(record: RepoRecord, excluded_repos: set[str]) -> RepoRecord:
    """Score a repository and list the signals that moved the score."""

    haystack = " ".join(
        [
            record.repo_slug,
            record.description or "",
            " ".join(record.topics),
        ]
    ).lower()

    # The posted name may redirect, so the address GitHub returned is checked too.
    names = {
        record.repo_slug.casefold(),
        record.html_url.casefold().removeprefix("https://github.com/"),
    }
    if names & {slug.casefold() for slug in excluded_repos}:
        record.score = -9999.0
        record.rationale = "Excluded: the repository is on the exclusion list."
        return record

    score = min(record.stars, 3000) / 100
    signals: list[str] = []
    buckets: list[str] = []

    for bucket, keywords in KEYWORD_BUCKETS.items():
        if any(contains_keyword(haystack, keyword) for keyword in keywords):
            score += 20
            buckets.append(bucket.replace("_", " "))
    if buckets:
        signals.append(f"keywords in the repository: {', '.join(buckets)}")

    if 5 <= record.stars <= 2000:
        score += 18
        signals.append("between 5 and 2,000 stars")
    elif record.stars > 20000:
        score -= 15
        signals.append("more than 20,000 stars")

    if len(record.source_languages) >= 2:
        score += 12
        signals.append("found in searches in two or more languages")

    now = datetime.now(UTC)
    if record.pushed_at:
        age_days = (now - record.pushed_at).days
        if age_days <= 90:
            score += 14
            signals.append("pushed in the last 90 days")
        elif age_days > 730:
            score -= 8
            signals.append("no push in the last 730 days")

    if len(record.source_tweets) >= 3:
        score += 10
        signals.append("linked in three or more posts")

    record.score = score
    record.rationale = "; ".join(signals) or "none matched"
    return record


def contains_keyword(haystack: str, keyword: str) -> bool:
    """Match ASCII keywords on token boundaries while preserving non-ASCII recall."""

    if not keyword.isascii():
        return keyword in haystack
    pattern = re.compile(rf"(?<![a-z0-9]){re.escape(keyword)}(?![a-z0-9])")
    return pattern.search(haystack) is not None
