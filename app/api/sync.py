"""Sync endpoints for manual ingestion runs.

Routes are intentionally thin: validate input, call a service, return summary.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models.listening_event import ListeningEvent
from app.services.lastfm_enrichment_service import LastfmEnrichmentService, LastfmTagEnrichmentSummary
from app.services.lastfm_ingestion_service import LastfmIngestionService, LastfmSyncSummary
from app.services.spotify_ingestion_service import SpotifyIngestionService, SpotifySyncSummary

router = APIRouter(prefix="/sync", tags=["sync"])


class LastfmSyncResponse(BaseModel):
    user: str
    mode: str
    sync_status: str
    pages_processed: int
    fetched: int
    raw_created: int
    events_created: int
    events_skipped_duplicates: int
    events_skipped_missing_date: int
    events_skipped_missing_required_names: int
    historical_sync_complete: bool
    latest_synced_scrobble_unix: int | None
    oldest_synced_scrobble_unix: int | None
    last_backfill_page_reached: int
    last_error: str | None


class SpotifySyncResponse(BaseModel):
    top_tracks_fetched: int
    top_artists_fetched: int
    saved_tracks_fetched: int
    recently_played_fetched: int
    raw_top_tracks_created: int
    raw_top_tracks_skipped_duplicates: int
    raw_top_artists_created: int
    raw_top_artists_skipped_duplicates: int
    raw_saved_tracks_created: int
    raw_saved_tracks_skipped_duplicates: int
    raw_recently_played_created: int
    raw_recently_played_skipped_duplicates: int
    canonical_artists_upserted: int
    canonical_tracks_upserted: int
    auth_note: str


class ListeningEventDebugRow(BaseModel):
    id: int
    source: str
    artist_name: str
    track_name: str
    album_name: str | None
    occurred_at: datetime


class LastfmTagEnrichmentResponse(BaseModel):
    candidate_tracks: int
    track_tags_upserted: int
    album_tags_upserted: int
    track_tag_calls_failed: int
    album_tag_calls_failed: int


@router.post("/lastfm", response_model=LastfmSyncResponse)
def sync_lastfm(
    user: str | None = Query(default=None, min_length=1),
    db: Session = Depends(get_db),
) -> LastfmSyncResponse:
    try:
        settings = get_settings()
        resolved_user = LastfmIngestionService.resolve_sync_user(
            query_user=user,
            default_user=settings.lastfm_username,
        )
        service = LastfmIngestionService(db)
        summary: LastfmSyncSummary = service.sync_smart(user=resolved_user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return LastfmSyncResponse(user=resolved_user, **summary.__dict__)


@router.get("/lastfm/debug/events", response_model=list[ListeningEventDebugRow])
def get_lastfm_recent_events(
    limit: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[ListeningEventDebugRow]:
    """Simple debug endpoint to inspect recent Last.fm normalized rows."""

    statement = (
        select(ListeningEvent)
        .where(ListeningEvent.source == "lastfm")
        .order_by(ListeningEvent.occurred_at.desc())
        .limit(limit)
    )
    rows = db.scalars(statement).all()
    return [
        ListeningEventDebugRow(
            id=row.id,
            source=row.source,
            artist_name=row.artist_name,
            track_name=row.track_name,
            album_name=row.album_name,
            occurred_at=row.occurred_at,
        )
        for row in rows
    ]


@router.post("/lastfm/enrich-tags", response_model=LastfmTagEnrichmentResponse)
def enrich_lastfm_tags(
    limit: int = Query(100, ge=1, le=500),
    max_tags_per_item: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
) -> LastfmTagEnrichmentResponse:
    """Optional enrichment endpoint that fetches Last.fm top tags."""

    service = LastfmEnrichmentService(db)
    summary: LastfmTagEnrichmentSummary = service.enrich_top_tags(
        limit=limit,
        max_tags_per_item=max_tags_per_item,
    )
    return LastfmTagEnrichmentResponse(**summary.__dict__)


@router.post("/spotify", response_model=SpotifySyncResponse)
def sync_spotify(
    limit: int = Query(20, ge=1, le=50),
    time_range: str = Query("medium_term"),
    db: Session = Depends(get_db),
) -> SpotifySyncResponse:
    """Sync Spotify enrichment payloads using locally stored OAuth token."""

    try:
        service = SpotifyIngestionService.from_stored_oauth(db)
        summary: SpotifySyncSummary = service.sync_all(
            limit=limit,
            time_range=time_range,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Spotify sync failed: {exc}") from exc

    return SpotifySyncResponse(
        **summary.__dict__,
        auth_note="Using locally stored Spotify OAuth token from spotify_oauth_tokens.",
    )
