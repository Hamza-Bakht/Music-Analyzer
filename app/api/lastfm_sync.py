"""Smart Last.fm sync API endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.services.lastfm_ingestion_service import LastfmIngestionService, LastfmSyncSummary

router = APIRouter(prefix="/api/lastfm", tags=["lastfm-sync"])


class LastfmSmartSyncResponse(BaseModel):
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
    completed_at: datetime


@router.post("/sync", response_model=LastfmSmartSyncResponse)
def sync_lastfm_smart(
    user: str | None = Query(default=None, min_length=1),
    db: Session = Depends(get_db),
) -> LastfmSmartSyncResponse:
    """Run smart Last.fm sync: full history once, incremental on later runs."""

    settings = get_settings()
    resolved_user = LastfmIngestionService.resolve_sync_user(
        query_user=user,
        default_user=settings.lastfm_username,
    )

    try:
        service = LastfmIngestionService(db)
        summary: LastfmSyncSummary = service.sync_smart(user=resolved_user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Last.fm smart sync failed: {exc}") from exc

    return LastfmSmartSyncResponse(
        **summary.__dict__,
        completed_at=datetime.now(tz=timezone.utc),
    )

