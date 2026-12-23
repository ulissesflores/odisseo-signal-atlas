# Changelog

All notable changes to `Odisseo Signal Atlas` will be documented in this file.

## [Unreleased]

### Added

- Sequential GitHub repository inspection mode for reviewing one cached candidate at a time without calling the X API
- Dedicated inspection state tracking and per-repository Markdown reports in `output/repo-insights/`
- CLI commands for `inspect` and `inspect-next`

### Changed

- Reports list the signals measured for each repository instead of a fixed sentence of praise. A `cache/ranked.json` from an earlier version keeps the old sentence until a run looks the repository up again
- Reports say they were generated with the tool, not by a named person
- `make smoke`, `make run` and the launcher without a command work again
- Search topics no longer count as repository keywords, which lowers some scores
- Searches that go back more than one batch no longer skip the hours between batches
- A smoke run keeps its own history, so a full run does not skip the windows it sampled
- Failed GitHub lookups are counted in the report, and those repositories keep their previous entry; deleted repositories (404) are dropped and not counted
- `inspect` ignores letter case in repository names
- With X recent search, look-back and backfill are limited to 7 days, the limit of that endpoint
- Repository names that differ only in letter case count as one repository, also in the exclusion list
- "orchestration" and "orchestrator" now count as agent keywords, which raises some scores
- Topic keywords in an inspected README match whole words, so "storage" no longer counts as "rag"
- Configuration loading now supports inspection-only commands without requiring an X bearer token
- Environment examples now document inspection state and repo-insight output paths

## [0.1.0] - 2026-03-19

### Added

- Initial public repository foundation
- Local-first environment configuration
- Multilingual discovery pipeline for X + GitHub
- Engineering docs, ADRs, changelog, security policy, and contribution guide
- Automated tests, lint configuration, and CI workflow
- Public package metadata, license, and CLI-first ADR
- Time-sliced query history, stronger language coverage, and replay-safe local runs
- Rate-limit-aware X execution with resumable candidate cache and incremental progress saves
- Automatic Markdown snapshots for every run and adaptive backfill to older days until the target or configured ceiling
