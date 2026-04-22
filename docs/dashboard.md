# Streamlit Dashboard

## Overview

This dashboard is a Streamlit-first, portfolio-quality MVP for **Media Taste Analyzer**.
It intentionally prioritizes:

- real backend data (no fake blended analytics)
- explicit architecture and readable code
- honest source labeling (Last.fm history vs Spotify enrichment)

## Architecture

`dashboard/` is split by responsibility:

- `app.py`: entrypoint, sidebar controls, data loading, section orchestration
- `api_client.py`: backend API wrapper with clear success/error results
- `theme.py`: page config and custom CSS (dark-midnight + warm orange accent)
- `components.py`: reusable UI primitives (cards, section headers, error blocks)
- `sections/`: one renderer per dashboard section
  - `overview.py`
  - `top_artists.py`
  - `top_tracks.py`
  - `monthly_trends.py`
  - `listener_profile.py`
  - `sources.py`

## Backend Integration

The dashboard fetches real JSON from existing FastAPI endpoints:

- `GET /analytics/overview`
- `GET /analytics/top-artists?limit=10`
- `GET /analytics/top-tracks?limit=10`
- `GET /analytics/monthly-listens`
- `GET /analytics/listener-profile`
- `GET /sync/lastfm/debug/events?limit=20`

Optional control action:

- `POST /api/lastfm/sync` (triggered from sidebar button)

Base URL is configurable in the sidebar and defaults to:

- `http://127.0.0.1:8000`

## Date Range Filtering

Dashboard controls include preset and custom date ranges:

- last 30 days
- last 90 days (recommended default)
- last 6 months
- last 12 months
- all time
- custom start/end

The selected range is sent to analytics endpoints via:

- `start_date=YYYY-MM-DD`
- `end_date=YYYY-MM-DD`

Semantics:

- start is inclusive
- end is inclusive by day (backend converts to end-exclusive datetime internally)

## Design Adaptation (Mockup -> Streamlit)

Mapped directly:

- dark-mode-first styling
- warm accent highlights
- left sidebar controls
- card-like sections
- chart + table data density

Simplified due to Streamlit constraints:

- true sticky scrolling sections and highly custom layout interactions
- fully custom frontend animation behavior

Instead, the app uses section anchors and sidebar shortcuts to emulate a structured,
analytics-product feel while remaining maintainable in Streamlit.

## Data Truth and Scope

- **Listening history from Last.fm:** overview, top artists/tracks, monthly trends, most
  profile computations rely on normalized `listening_events`.
- **Spotify-enriched metadata:** currently used for enrichment/canonical data quality.
- **No fake full blended metrics:** dashboard labels sections honestly and avoids claims
  not supported by current backend semantics.

## Run Locally

1. Ensure backend is running:

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

2. Install dependencies (if needed):

```powershell
.\.venv\Scripts\pip.exe install -e .
```

3. Run Streamlit dashboard:

```powershell
.\.venv\Scripts\streamlit.exe run dashboard/app.py
```

## Current Limitations

- Streamlit layout cannot perfectly replicate bespoke sticky web-app interactions.
- Listener profile metrics are backend heuristics and should be read directionally.
- Full cross-source blending is future work until backend explicitly supports it.
