"""Analytics read endpoints.

Routes remain thin and delegate business/query logic to `AnalyticsService`.
"""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.repositories.analytics_repository import DateRangeFilter
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    ListenerProfileResponse,
    MonthlyListensResponse,
    TopArtistsResponse,
    TopTracksResponse,
)
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])


def build_date_range_filter(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
) -> DateRangeFilter | None:
    """Parse and validate date query params for analytics endpoints."""

    try:
        return AnalyticsService.build_date_range_filter(start_date=start_date, end_date=end_date)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/overview", response_model=AnalyticsOverviewResponse)
def get_analytics_overview(
    date_range: DateRangeFilter | None = Depends(build_date_range_filter),
    db: Session = Depends(get_db),
) -> AnalyticsOverviewResponse:
    """Return high-level listening totals."""

    service = AnalyticsService(db)
    return service.get_overview(date_range=date_range)


@router.get("/top-artists", response_model=TopArtistsResponse)
def get_top_artists(
    limit: int = Query(10, ge=1, le=100),
    date_range: DateRangeFilter | None = Depends(build_date_range_filter),
    db: Session = Depends(get_db),
) -> TopArtistsResponse:
    """Return top artists by play count."""

    service = AnalyticsService(db)
    return service.get_top_artists(limit=limit, date_range=date_range)


@router.get("/top-tracks", response_model=TopTracksResponse)
def get_top_tracks(
    limit: int = Query(10, ge=1, le=100),
    date_range: DateRangeFilter | None = Depends(build_date_range_filter),
    db: Session = Depends(get_db),
) -> TopTracksResponse:
    """Return top tracks by play count."""

    service = AnalyticsService(db)
    return service.get_top_tracks(limit=limit, date_range=date_range)


@router.get("/monthly-listens", response_model=MonthlyListensResponse)
def get_monthly_listens(
    date_range: DateRangeFilter | None = Depends(build_date_range_filter),
    db: Session = Depends(get_db),
) -> MonthlyListensResponse:
    """Return listen counts grouped by month."""

    service = AnalyticsService(db)
    return service.get_monthly_listens(date_range=date_range)


@router.get("/listener-profile", response_model=ListenerProfileResponse)
def get_listener_profile(
    date_range: DateRangeFilter | None = Depends(build_date_range_filter),
    db: Session = Depends(get_db),
) -> ListenerProfileResponse:
    """Return loyalty/exploration/diversity/drift profile metrics."""

    service = AnalyticsService(db)
    return service.get_listener_profile(date_range=date_range)
