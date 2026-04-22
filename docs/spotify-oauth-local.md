# Spotify OAuth (Local Development)

## Why we store tokens in the database

For this project phase we use a single explicit table, `spotify_oauth_tokens`, instead of
session cookies or encrypted secret stores.

Pros:

- very easy to inspect and debug while learning
- works across app restarts
- keeps sync endpoint simple (`/sync/spotify` just loads one token row)

Tradeoffs:

- not production-grade secret management
- currently single-user local assumption (`provider_key = spotify_local`)
- OAuth `state` is stored in-process only (cleared on app restart)

## End-to-end flow

1. Open `GET /auth/spotify/login`.
2. App redirects to Spotify authorization URL with required scopes.
3. Spotify redirects to `SPOTIFY_REDIRECT_URI` with `code`.
4. Callback validates one-time `state` value from login route.
5. Callback route exchanges code at `https://accounts.spotify.com/api/token`.
6. Access/refresh token + expiry metadata are stored in `spotify_oauth_tokens`.
7. `POST /sync/spotify` uses stored access token.
8. If token is expired and refresh token exists, app refreshes token automatically.

## Required environment variables

- `SPOTIFY_CLIENT_ID`
- `SPOTIFY_CLIENT_SECRET`
- `SPOTIFY_REDIRECT_URI` (must match Spotify Developer Dashboard)

## Local run steps

1. Set environment values in `.env`.
2. Run migrations:
   - `.\.venv\Scripts\alembic.exe upgrade head`
3. Start app:
   - `.\.venv\Scripts\uvicorn.exe app.main:app --reload`
4. Open browser:
   - `http://127.0.0.1:8000/auth/spotify/login`
5. After callback succeeds, run:
   - `curl -X POST "http://127.0.0.1:8000/sync/spotify?limit=20&time_range=medium_term"`
