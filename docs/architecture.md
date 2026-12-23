# Architecture

`Odisseo Signal Atlas` is a local-first tool with seven layers:

1. Configuration loading and environment layering
2. Query generation about Claude and MCP in multiple languages
3. Time-sliced query planning and persistent query history
4. Rate-limit-aware external discovery clients for X and GitHub
5. Normalization, ranking, and report assembly
6. Incremental cache persistence, resumable candidates, and observability
7. CLI execution

## Runtime flow

1. Load settings from `.env` files and process environment.
2. Build multilingual X queries from seed terms, topic presets, and recent-search windows.
3. Continue scanning older recent-search windows until the target or the configured backfill ceiling is reached.
   X recent search covers the last 7 days, so the ceiling is never above 7 with that endpoint.
4. Skip historical query slices already recorded in the local query-history cache.
   Skipped windows still advance the backfill cursor so the run keeps moving backward.
5. Search the X API, pace requests, and wait for reset windows when X returns `429`.
6. Normalize GitHub links into canonical repository slugs.
7. Enrich each slug with GitHub metadata.
8. Apply exclusion rules and quality scoring.
9. Persist query history and candidate cache after each completed query so interrupted runs can resume.
10. Write a Markdown snapshot for running, failed, or completed executions.
11. Surface the result through a local CLI and CI-safe automation.

## Design constraints

- local-first
- public-repo quality
- deterministic report format
- explicit environment boundaries
- no secrets in versioned files
- CLI-first runtime surface
- a completed query window is not searched again, except the live one
- long-running executions must survive rate-limit interruptions
