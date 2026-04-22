# Source Mapping

## Last.fm -> internal mapping

Current input endpoint: `user.getrecenttracks`

For each Last.fm track object:

- `artist_name_raw` <- `track["artist"]["#text"]`
- `track_name_raw` <- `track["name"]`
- `album_name_raw` <- `track["album"]["#text"]`
- `lastfm_track_mbid` <- `track["mbid"]`
- `lastfm_artist_mbid` <- `track["artist"]["mbid"]`
- `scrobbled_at` <- `track["date"]["uts"]` converted from unix seconds to UTC datetime
- `payload_json` <- full raw `track` object

Normalization to `listening_events`:

- `source` = `"lastfm"`
- `occurred_at` <- `scrobbled_at`
- `artist_name` <- cleaned `artist_name_raw`
- `track_name` <- cleaned `track_name_raw`
- `album_name` <- cleaned `album_name_raw`
- `raw_artist_name` / `raw_track_name` / `raw_album_name` <- raw cleaned strings
- `raw_scrobble_id` <- foreign key to `raw_lastfm_scrobbles.id`

Rules:

- Empty strings become `None`.
- Missing `date.uts` means raw row is stored, normalized event is skipped.

## Current duplicate strategy for Last.fm

Deduplication key:

- `source`
- `raw_artist_name`
- `raw_track_name`
- `occurred_at`

Tradeoff:

- Simple and understandable for early iterations.
- Can still produce duplicates when source names vary slightly (case/spelling changes).

## Spotify enrichment direction (current scaffold)

Current first-stage endpoint: `GET /me/top/tracks`

For each Spotify top-track item:

- Save full payload in `raw_spotify_tracks`.
- Upsert primary artist into `canonical_artists`:
  - `source = "spotify"`
  - `source_artist_id = artist.id`
  - `name = artist.name`
- Upsert track into `canonical_tracks`:
  - `source = "spotify"`
  - `source_track_id = track.id`
  - `name = track.name`
  - optional `canonical_artist_id` link

Planned later:

- Add full OAuth callback/token lifecycle.
- Ingest saved tracks and recently played into their raw tables.
- Build cross-source matching between Last.fm listens and Spotify entities.
