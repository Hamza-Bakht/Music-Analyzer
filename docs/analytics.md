# Analytics Endpoints (Read Layer)

## Purpose

This document explains the first analytics read layer built on top of ingested data.
It follows explicit separation:

- repository: SQL queries only
- service: business-level response mapping
- API routes: thin HTTP handlers

## Endpoints

### Date range query params (all analytics endpoints)

Supported optional query params:

- `start_date` (ISO date, e.g. `2026-01-01`)
- `end_date` (ISO date, e.g. `2026-04-22`)

Semantics used consistently across endpoints:

- `start_date` is **inclusive** (`occurred_at >= start_date 00:00:00 UTC`)
- `end_date` is **inclusive by day** (implemented internally as `occurred_at < end_date + 1 day`)

Validation:

- invalid date format returns HTTP 422 from request validation
- `start_date > end_date` returns HTTP 400 with a clear error message

### `GET /analytics/overview`

Returns:

- `total_listening_events`: total rows in `listening_events`
- `total_unique_artists`: distinct `artist_name` values
- `total_unique_tracks`: distinct (`artist_name`, `track_name`) pairs

### `GET /analytics/top-artists?limit=10`

Returns top artist rows:

- `artist_name`
- `play_count`

Ordered by descending play count, then artist name (stable tie-breaker).

### `GET /analytics/top-tracks?limit=10`

Returns top track rows:

- `artist_name`
- `track_name`
- `play_count`

Ordered by descending play count, then artist and track names.

### `GET /analytics/monthly-listens`

Returns month buckets:

- `month_start` (UTC, produced via `date_trunc('month', occurred_at)`)
- `play_count`

Ordered ascending by month.

### `GET /analytics/listener-profile`

Returns profile metrics:

- `loyalty_score`
- `exploration_score`
- `diversity_score`
- `recent_taste_drift`
- `explanations` (formula notes for each metric)

Metric definitions:

- `loyalty_score`: percent of all-time plays that come from your top 5 artists.
- `exploration_score`: percent of recent 30-day plays from artists absent in prior 30 days.
- `diversity_score`: normalized Shannon entropy over artist distribution in last 180 days.
- `recent_taste_drift`: 1 minus overlap between artist distributions of recent vs prior 30-day windows.

## Tables Used

Primary analytics source in this phase:

- `listening_events`

Not used directly yet for endpoint output:

- raw source tables (`raw_lastfm_scrobbles`, `raw_spotify_*`)
- canonical Spotify tables (`canonical_artists`, `canonical_tracks`) (enriched for later use)

Those can be used later when cross-source identity matching is stronger.

## Current Limitations

- string-based grouping: no fuzzy matching or alias resolution
- no cross-source entity reconciliation yet
- monthly query uses database UTC interpretation of `occurred_at`
- no LLM summaries in this phase
- endpoint counts reflect current ingestion quality of `listening_events`
- profile metrics are heuristic and should be interpreted directionally, not as absolute truth
