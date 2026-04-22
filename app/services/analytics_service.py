"""Service layer for analytics read endpoints."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from math import log

from sqlalchemy.orm import Session

from app.repositories.analytics_repository import AnalyticsRepository, ArtistPlayCountRow, DateRangeFilter
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    ListenerProfileMetricExplanation,
    ListenerProfileResponse,
    MonthlyListensItem,
    MonthlyListensResponse,
    TopArtistItem,
    TopArtistsResponse,
    TopTrackItem,
    TopTracksResponse,
)


class AnalyticsService:
    """Coordinates analytics repository calls and maps them into response schemas."""

    def __init__(self, db: Session) -> None:
        self._repo = AnalyticsRepository(db)

    def get_overview(self, *, date_range: DateRangeFilter | None = None) -> AnalyticsOverviewResponse:
        """Return high-level counts used by the overview endpoint."""

        return AnalyticsOverviewResponse(
            total_listening_events=self._repo.get_total_listening_events(date_range=date_range),
            total_unique_artists=self._repo.get_total_unique_artists(date_range=date_range),
            total_unique_tracks=self._repo.get_total_unique_tracks(date_range=date_range),
        )

    def get_top_artists(
        self,
        *,
        limit: int,
        date_range: DateRangeFilter | None = None,
    ) -> TopArtistsResponse:
        """Return top artists ranking with play counts."""

        rows = self._repo.get_top_artists_by_play_count(limit=limit, date_range=date_range)
        return TopArtistsResponse(
            limit=limit,
            items=[TopArtistItem(artist_name=row.artist_name, play_count=row.play_count) for row in rows],
        )

    def get_top_tracks(
        self,
        *,
        limit: int,
        date_range: DateRangeFilter | None = None,
    ) -> TopTracksResponse:
        """Return top tracks ranking with play counts."""

        rows = self._repo.get_top_tracks_by_play_count(limit=limit, date_range=date_range)
        return TopTracksResponse(
            limit=limit,
            items=[
                TopTrackItem(
                    artist_name=row.artist_name,
                    track_name=row.track_name,
                    play_count=row.play_count,
                )
                for row in rows
            ],
        )

    def get_monthly_listens(self, *, date_range: DateRangeFilter | None = None) -> MonthlyListensResponse:
        """Return month-bucketed listening activity."""

        rows = self._repo.get_monthly_listening_event_counts(date_range=date_range)
        return MonthlyListensResponse(
            items=[MonthlyListensItem(month_start=row.month_start, play_count=row.play_count) for row in rows]
        )

    def get_listener_profile(self, *, date_range: DateRangeFilter | None = None) -> ListenerProfileResponse:
        """Return listener profile metrics based on explicit deterministic formulas."""

        now = datetime.now(tz=timezone.utc)
        anchor_end = date_range.end_exclusive if date_range and date_range.end_exclusive else now
        range_start = date_range.start_inclusive if date_range else None

        recent_start, recent_end = self._clamp_window(
            window_start=anchor_end - timedelta(days=30),
            window_end=anchor_end,
            range_start=range_start,
            range_end=anchor_end,
        )
        prior_start, prior_end = self._clamp_window(
            window_start=anchor_end - timedelta(days=60),
            window_end=anchor_end - timedelta(days=30),
            range_start=range_start,
            range_end=anchor_end,
        )
        diversity_start, diversity_end = self._clamp_window(
            window_start=anchor_end - timedelta(days=180),
            window_end=anchor_end,
            range_start=range_start,
            range_end=anchor_end,
        )

        all_time_artist_rows = self._repo.get_top_artists_by_play_count(limit=10_000, date_range=date_range)
        total_all_time_events = sum(row.play_count for row in all_time_artist_rows)

        recent_artist_rows = self._rows_for_window(recent_start, recent_end)
        prior_artist_rows = self._rows_for_window(prior_start, prior_end)
        diversity_rows = self._rows_for_window(diversity_start, diversity_end)

        loyalty_score = self._compute_loyalty_score(all_time_artist_rows, total_all_time_events)
        exploration_score = self._compute_exploration_score(recent_artist_rows, prior_artist_rows)
        diversity_score = self._compute_diversity_score(diversity_rows)
        recent_taste_drift = self._compute_recent_taste_drift(recent_artist_rows, prior_artist_rows)

        return ListenerProfileResponse(
            loyalty_score=loyalty_score,
            exploration_score=exploration_score,
            diversity_score=diversity_score,
            recent_taste_drift=recent_taste_drift,
            explanations=[
                ListenerProfileMetricExplanation(
                    name="loyalty_score",
                    definition="Share of all-time plays attributable to top 5 artists.",
                    range_hint="0 = no concentration, 100 = all plays from top 5 artists.",
                ),
                ListenerProfileMetricExplanation(
                    name="exploration_score",
                    definition="Share of recent-30-day plays from artists not heard in the prior 30-day window.",
                    range_hint="0 = no new artists recently, 100 = all recent plays are new artists.",
                ),
                ListenerProfileMetricExplanation(
                    name="diversity_score",
                    definition="Normalized Shannon entropy over artist distribution for last 180 days.",
                    range_hint="0 = one artist dominates, 100 = very balanced distribution.",
                ),
                ListenerProfileMetricExplanation(
                    name="recent_taste_drift",
                    definition="1 minus weighted overlap of recent vs prior 30-day artist distributions.",
                    range_hint="0 = very stable taste, 100 = strong shift in artist mix.",
                ),
            ],
        )

    @staticmethod
    def build_date_range_filter(
        *,
        start_date: date | None,
        end_date: date | None,
    ) -> DateRangeFilter | None:
        """Build reusable datetime bounds from API-level date inputs.

        Semantics:
        - `start_date` is inclusive at 00:00:00 UTC
        - `end_date` is inclusive by day, implemented as `< end_date + 1 day`
        """

        if start_date is None and end_date is None:
            return None
        if start_date and end_date and start_date > end_date:
            raise ValueError("start_date must be less than or equal to end_date.")

        start_dt = (
            datetime.combine(start_date, time.min, tzinfo=timezone.utc)
            if start_date is not None
            else None
        )
        end_dt_exclusive = (
            datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=timezone.utc)
            if end_date is not None
            else None
        )
        return DateRangeFilter(start_inclusive=start_dt, end_exclusive=end_dt_exclusive)

    def _rows_for_window(
        self,
        start_inclusive: datetime | None,
        end_exclusive: datetime | None,
    ) -> list[ArtistPlayCountRow]:
        if start_inclusive is None or end_exclusive is None or start_inclusive >= end_exclusive:
            return []
        return self._repo.get_artist_play_counts_in_window(
            start_inclusive=start_inclusive,
            end_exclusive=end_exclusive,
        )

    @staticmethod
    def _clamp_window(
        *,
        window_start: datetime,
        window_end: datetime,
        range_start: datetime | None,
        range_end: datetime,
    ) -> tuple[datetime | None, datetime | None]:
        start = max(window_start, range_start) if range_start is not None else window_start
        end = min(window_end, range_end)
        if start >= end:
            return None, None
        return start, end

    @staticmethod
    def _compute_loyalty_score(all_time_artist_rows: list, total_all_time_events: int) -> float:
        if total_all_time_events <= 0:
            return 0.0
        top_5 = all_time_artist_rows[:5]
        concentrated_plays = sum(row.play_count for row in top_5)
        return round(100.0 * concentrated_plays / total_all_time_events, 2)

    @staticmethod
    def _compute_exploration_score(recent_artist_rows: list, prior_artist_rows: list) -> float:
        total_recent = sum(row.play_count for row in recent_artist_rows)
        if total_recent <= 0:
            return 0.0

        prior_artists = {row.artist_name for row in prior_artist_rows}
        plays_from_new_artists = sum(
            row.play_count for row in recent_artist_rows if row.artist_name not in prior_artists
        )
        return round(100.0 * plays_from_new_artists / total_recent, 2)

    @staticmethod
    def _compute_diversity_score(rows: list) -> float:
        total = sum(row.play_count for row in rows)
        if total <= 0:
            return 0.0
        if len(rows) <= 1:
            return 0.0

        # Shannon entropy normalized by log(number_of_artists).
        entropy = 0.0
        for row in rows:
            p = row.play_count / total
            if p > 0:
                entropy -= p * log(p)
        max_entropy = log(len(rows))
        if max_entropy <= 0:
            return 0.0
        return round(100.0 * (entropy / max_entropy), 2)

    @staticmethod
    def _compute_recent_taste_drift(recent_artist_rows: list, prior_artist_rows: list) -> float:
        recent_total = sum(row.play_count for row in recent_artist_rows)
        prior_total = sum(row.play_count for row in prior_artist_rows)
        if recent_total <= 0 or prior_total <= 0:
            return 0.0

        recent_distribution = Counter({row.artist_name: row.play_count / recent_total for row in recent_artist_rows})
        prior_distribution = Counter({row.artist_name: row.play_count / prior_total for row in prior_artist_rows})
        all_artists = set(recent_distribution.keys()) | set(prior_distribution.keys())
        overlap = sum(min(recent_distribution[a], prior_distribution[a]) for a in all_artists)
        drift = max(0.0, 1.0 - overlap)
        return round(100.0 * drift, 2)
