# Enrichment Flow

## Purpose

This phase adds explicit metadata enrichment before any LLM summary layer.

Goals:

- improve canonical Spotify artist/track quality
- capture optional Last.fm semantic tags
- support stronger profile metrics and future analytics

## Phase A: Spotify Enrichment

`POST /sync/spotify` now ingests multiple Spotify endpoints in one run:

- top tracks (`GET /me/top/tracks`)
- top artists (`GET /me/top/artists`)
- saved tracks (`GET /me/tracks`)
- recently played (`GET /me/player/recently-played`)

Raw storage remains explicit:

- `raw_spotify_tracks`
- `raw_spotify_artists`
- `raw_spotify_saved_tracks`
- `raw_spotify_recently_played`

Canonical upserts now include richer fields:

- `canonical_artists`: `name`, `genres_csv`, `popularity`
- `canonical_tracks`: `name`, `album_name`, `duration_ms`, `popularity`, `explicit`, `canonical_artist_id`

## Phase B: Last.fm Tags Enrichment (Optional)

New Last.fm client methods:

- `track.getTopTags`
- `album.getTopTags`

New optional enrichment endpoint:

- `POST /sync/lastfm/enrich-tags?limit=100&max_tags_per_item=5`

New tables:

- `lastfm_track_tags`
- `lastfm_album_tags`

Tradeoffs:

- tags are community-generated and can be noisy/inconsistent
- enrichment API calls add network latency and possible rate-limit failures
- MBID coverage is incomplete in current normalized model, so some joins use name-based identity

## Tag/Genre Sources

- genres: Spotify artist payload (`genres`) flattened into `genres_csv`
- popularity: Spotify `popularity` field when provided
- Last.fm tags: `track.getTopTags` and `album.getTopTags` payloads (`name`, `count`)

## Current Limitations

- no fuzzy cross-source matching yet
- no entity alias resolution yet
- some Spotify track payloads omit popularity
- Last.fm tags are optional and may be sparse for less-known items
- no LLM interpretation layer in this phase (intentionally deferred)
