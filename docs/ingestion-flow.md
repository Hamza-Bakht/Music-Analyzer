# Ingestion Flow

## Goals of this design

- Keep the first ingestion architecture explicit and beginner-friendly.
- Persist raw API payloads before normalization.
- Keep API routes thin and orchestration in services.
- Keep database access isolated in repositories.

## Layer responsibilities

- `app/clients/*`: external HTTP API communication only.
- `app/repositories/*`: SQLAlchemy queries/inserts/upserts only.
- `app/services/*`: orchestration/business flow (fetch, parse, validate, persist).
- `app/api/*`: request/response handlers that call services and return summaries.

## Last.fm flow

1. `POST /api/lastfm/sync` (or legacy `POST /sync/lastfm`) receives optional `user`.
2. Route creates `LastfmIngestionService`.
3. Service calls `LastfmClient.get_recent_tracks(...)`.
4. For each track:
   - map fields and clean empty strings to `None`,
   - insert raw row into `raw_lastfm_scrobbles`,
   - if `date.uts` is missing, skip normalized event,
   - otherwise dedupe check on (`source`, `raw_artist_name`, `raw_track_name`, `occurred_at`),
   - insert `listening_events` when not duplicate.
5. Smart mode behavior:
   - first run: full-history backfill (`limit=200`, `page=1..N`),
   - later runs: incremental sync from latest timestamp with a 5-minute overlap.
6. Username resolution order:
   - use query `user` if provided,
   - otherwise use `LASTFM_USERNAME` from environment config,
   - otherwise return HTTP 400 with setup guidance.
7. Route returns sync status + page counters + inserted/skipped counters.

## Spotify OAuth flow (local development)

1. Call `GET /auth/spotify/login`.
2. Route redirects browser to Spotify consent screen with scopes:
   - `user-top-read`
   - `user-library-read`
   - `user-read-recently-played`
3. Spotify redirects back to `GET /auth/spotify/callback?code=...&state=...`.
4. Callback route validates `state`, exchanges code for tokens, and stores them in `spotify_oauth_tokens`.
5. `POST /sync/spotify` loads stored token; if expired and refresh token exists, refreshes it.
6. Sync route creates `SpotifyClient` and `SpotifyIngestionService`.
7. Service fetches current profile + top tracks.
8. For each track:
   - insert raw row in `raw_spotify_tracks` (dedupe by user + track + endpoint),
   - upsert `canonical_artists` for primary artist,
   - upsert `canonical_tracks` linked to canonical artist.
9. Route returns summary + auth note.

## Spotify enrichment expansion

`POST /sync/spotify` now also ingests:

- top artists (`/me/top/artists`)
- saved tracks (`/me/tracks`)
- recently played (`/me/player/recently-played`)

Raw payloads are stored in their dedicated raw tables, and canonical Spotify entities are
upserted with richer metadata (genres/popularity for artists; album/duration/popularity/
explicit for tracks).

## Last.fm optional tags enrichment

Call `POST /sync/lastfm/enrich-tags` to fetch and store:

- track tags from `track.getTopTags`
- album tags from `album.getTopTags`

This step is intentionally optional so ingestion remains fast when semantic tags are not
needed.

## Raw vs normalized data

- Raw tables preserve source truth for replay and debugging:
  - `raw_lastfm_scrobbles`
  - `raw_spotify_tracks`
  - `raw_spotify_artists`
  - `raw_spotify_saved_tracks`
  - `raw_spotify_recently_played`
- Normalized/canonical tables support analytics and cross-source enrichment later:
  - `listening_events`
  - `canonical_artists`
  - `canonical_tracks`

## Why Last.fm and Spotify differ right now

- Last.fm endpoint already provides listening timestamps (`date.uts`), so we can write
  normalized `listening_events` immediately.
- Spotify scaffold is intentionally incremental: we first preserve raw payloads and build
  stable canonical records, then add richer normalization/matching in later phases.

## Commands

Run migrations:

```powershell
.\.venv\Scripts\alembic.exe upgrade head
```

Start app:

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

Trigger Last.fm sync:

```powershell
curl -X POST "http://127.0.0.1:8000/api/lastfm/sync?user=YOUR_LASTFM_USER"
# If LASTFM_USERNAME is configured in .env, user can be omitted:
curl -X POST "http://127.0.0.1:8000/api/lastfm/sync"
```

Inspect ingested Last.fm events:

```powershell
curl "http://127.0.0.1:8000/sync/lastfm/debug/events?limit=20"
```

Run Spotify OAuth + sync:

```powershell
curl "http://127.0.0.1:8000/auth/spotify/login"
curl -X POST "http://127.0.0.1:8000/sync/spotify?limit=20&time_range=medium_term"
```

Read analytics endpoints:

```powershell
curl "http://127.0.0.1:8000/analytics/overview"
curl "http://127.0.0.1:8000/analytics/top-artists?limit=10"
curl "http://127.0.0.1:8000/analytics/top-tracks?limit=10"
curl "http://127.0.0.1:8000/analytics/monthly-listens"
curl "http://127.0.0.1:8000/analytics/listener-profile"
curl -X POST "http://127.0.0.1:8000/sync/lastfm/enrich-tags?limit=100&max_tags_per_item=5"
```
