# Odisseo Signal Atlas

[![CI](https://github.com/ulissesflores/odisseo-signal-atlas/actions/workflows/ci.yml/badge.svg)](https://github.com/ulissesflores/odisseo-signal-atlas/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)

`Odisseo Signal Atlas` searches `X` for posts that mention Claude or MCP and link to GitHub, and ranks the repositories they cite.

It runs on your machine with your own `X` API token. For each repository it reads the GitHub metadata, computes a score from a fixed list of signals, and writes a Markdown report. A high score means that more of those signals matched, not that the repository is good.

The search goes back 7 days at most, the limit of [`X` recent search](https://docs.x.com/x-api/posts/search-recent-posts); with no settings file it goes back 3. The tool records which time windows it has already searched, saves candidates after each query, and waits and tries again when `X` answers `429`.

## At a glance

- Product: `Odisseo Signal Atlas`
- Brand: `Odisseo`
- Site: [ulissesflores.com](https://ulissesflores.com)
- Runtime surface: local-first Python CLI
- Package status: `0.1.0` alpha
- Primary outputs:
  - `output/odisseo-signal-atlas-report.md`
  - `output/repo-insights/`
- Core commands:
  - `run`
  - `smoke`
  - `inspect`
  - `inspect-next`

## What it does

- Builds queries in 14 languages; every query requires a Claude or MCP term, a GitHub link and a topic word such as "memory" or "voice"
- Scans recent `X` windows while avoiding already searched slices via `cache/query_history.json`
- Normalizes GitHub links into canonical repository slugs
- Enriches repositories with GitHub metadata and heuristic scoring
- Writes a Markdown report for every run
- Persists candidate and inspection state so long executions can resume

## Why this repository exists

People share Claude and MCP repositories in `X` posts, and the links are easy to lose. This tool collects them from recent posts and puts them in one ranked list for a person to review.

## Quick start

```bash
cp .env.example .env
cp .env.local.example .env.local
make install-dev
```

Put the tokens in `.env.local`, which git ignores:

- `ODISSEO_X_BEARER_TOKEN`
- `ODISSEO_GITHUB_TOKEN` for sustained enrichment runs

Both commands below make real `X` requests with your token. Start with the small one:

```bash
.venv/bin/python scripts/run_hunt.py smoke --target 10 --languages en,pt,es
```

Then run the search in all 14 languages:

```bash
.venv/bin/python scripts/run_hunt.py run \
  --target 500 \
  --languages en,pt,es,it,ru,ja,zh,ko,fr,de,ar,he,tr,id
```

Continue review without calling the `X` API again:

```bash
.venv/bin/python scripts/run_hunt.py inspect-next
.venv/bin/python scripts/run_hunt.py inspect --repo https://github.com/owner/repo
```

Those inspection commands read the ranked cache plus GitHub metadata only. They are useful while waiting for the next `X` rate-limit reset window.

## Pipeline

1. Load layered configuration from environment files and process environment
2. Generate queries with Claude or MCP terms for each language
3. Walk backward through recent windows until the target or the backfill limit (7 days at most) is reached
4. Skip windows already recorded in `cache/query_history.json`
5. Extract GitHub links from `X`, normalize repository slugs, and enrich metadata from GitHub
6. Rank candidates and export a Markdown report
7. Persist candidate and inspection state for resumable discovery and sequential review

## Outputs

- `output/odisseo-signal-atlas-report.md`: main report for each run. `ODISSEO_OUTPUT_FILE` changes the name; `.env.local.example` sets it to `output/odisseo-signal-atlas.local.md`
- `output/odisseo-signal-atlas.smoke.md`: report of the `smoke` command
- `output/repo-insights/`: one Markdown analysis per manually reviewed repository
- `cache/query_history.json`: history of the search windows already scanned
- `cache/candidates.json`: incremental repository candidate cache
- `cache/inspection_state.json`: state for `inspect-next`

The report lists the signals and the score order, but not the posts behind each repository. The score uses current GitHub data and the date of the run, so a later run can give a different order.

Candidates saved by earlier runs count toward the target. A run that already has enough of them makes no `X` request; delete `cache/candidates.json` to start again. Each completed run replaces the ranking that `inspect-next` reads; repositories whose GitHub lookup failed keep their previous entry, and those deleted from GitHub leave the ranking.

## What is stored on your machine

- `cache/candidates.json` keeps, for each post found: its text, the author's username, its id, language, date, public counts and links
- `cache/ranked.json` keeps the ranked repositories and the ids of the posts that cite them
- `cache/query_history.json` keeps the queries and their time windows; the `smoke` command uses `cache/query_history.smoke.json`

Git ignores the contents of `cache/` and `output/`. The tool does not delete stored posts; remove `cache/candidates.json` to clear them. Check the `X` developer terms before you keep or share post content.

## How the score works

| Signal | Points |
|---|---|
| Stars | 1 per 100 stars, 30 at most |
| Each keyword group matched (memory, agents, protocols, voice and retrieval) | +20 |
| Between 5 and 2,000 stars | +18 |
| Last push within 90 days | +14 |
| Found in searches in two or more languages | +12 |
| Linked in three or more posts | +10 |
| Last push more than 730 days ago | -8 |
| More than 20,000 stars | -15 |

Keywords are looked up in the repository name with its owner, the description and the GitHub topics. The report leaves out repositories on the exclusion list in `config.py` and those with a score of zero or less. The `inspect` commands do not count posts, and outside the saved ranking they do not know the search languages, so their score can be up to 22 points lower.

## Configuration

The project reads environment in this order:

1. Process environment variables
2. `.env.local`
3. `.env.<environment>`
4. `.env`

`ODISSEO_ENV` defaults to `local`. Set it in the process environment: inside a file it does not choose which file is read.

See:

- [.env.example](.env.example)
- [.env.local.example](.env.local.example)
- [.env.production.example](.env.production.example)

Keep real tokens only in ignored local files.

Recent-search control is configured with:

- `ODISSEO_X_LOOKBACK_DAYS`
- `ODISSEO_X_MAX_BACKFILL_DAYS`
- `ODISSEO_X_WINDOW_HOURS`
- `ODISSEO_X_REFRESH_LIVE_WINDOW`
- `ODISSEO_X_MIN_REQUEST_INTERVAL_SECONDS`
- `ODISSEO_X_RATE_LIMIT_DEFAULT_WAIT_SECONDS`
- `ODISSEO_X_RATE_LIMIT_MAX_WAIT_SECONDS`
- `ODISSEO_CANDIDATE_TARGET_MULTIPLIER`
- `ODISSEO_QUERY_HISTORY_FILE`
- `ODISSEO_INSPECTION_STATE_FILE`
- `ODISSEO_REPO_INSIGHTS_DIR`
- `ODISSEO_QUERY_HISTORY_RETENTION_DAYS`

If a run does not find enough repositories within the first recent-search slice, the pipeline keeps moving backward in time until it reaches the configured backfill limit. With `X` recent search, values above 7 days are reduced to 7. Every run writes a Markdown file, including progress or failure snapshots when final enrichment has not completed yet.

## Language strategy

The default matrix has 14 languages: English, Portuguese, Spanish, Italian, Russian, Japanese, Chinese, Korean, French, German, Arabic, Hebrew, Turkish and Indonesian. The search terms are in `config.py`. Russian, Japanese, Chinese, Korean and Arabic use the English Claude and MCP terms, with topic words of their own. `--languages` selects a subset.

## Engineering and maintenance

- Environment layering: `.env`, `.env.local`, `.env.production`
- Local-first execution with no notebook dependency
- Automated tests, lint, and type-check gates
- ADRs and architecture documentation
- Security guidance for public operation
- Public metadata and release hygiene

Common local commands:

```bash
make lint
make test
make typecheck
make smoke
make run
```

## Repository layout

```text
src/odisseo_signal_atlas/   application package
tests/                      regression and integration-style tests
scripts/                    local launchers
docs/adr/                   architecture decisions
.github/                    CI, templates, repository governance
```

## Documentation

- [Architecture](docs/architecture.md)
- [ADR 0001](docs/adr/0001-core-architecture.md)
- [ADR 0002](docs/adr/0002-environment-and-secrets.md)
- [ADR 0003](docs/adr/0003-public-branding-and-canonical-links.md)
- [ADR 0004](docs/adr/0004-cli-first-local-execution.md)
- [ADR 0005](docs/adr/0005-time-sliced-query-history.md)
- [ADR 0006](docs/adr/0006-sequential-repo-inspection.md)
- [Security](SECURITY.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
- [License](LICENSE)

## Current quality bar

The repository is considered acceptable only when:

- tests pass
- lint passes
- typecheck passes
- a smoke run succeeds (done by hand: it needs an `X` token)
- generated Markdown links to [ulissesflores.com](https://ulissesflores.com)

CI runs the tests, the lint and the type check. It does not run the smoke command.
