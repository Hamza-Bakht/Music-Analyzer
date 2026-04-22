"""Repository for read-side analytics queries.

The queries in this file are intentionally explicit and centered on `listening_events`
for the first analytics phase.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import Select, desc, distinct, func, select
from sqlalchemy.orm import Session

from app.models.listening_event import ListeningEvent


@dataclass
class ArtistPlayCountRow:
    """Lightweight row for artist ranking query results."""

    artist_name: str
    play_count: int


@dataclass
class TrackPlayCountRow:
    """Lightweight row for track ranking query results."""

    artist_name: str
    track_name: str
    play_count: int


@dataclass
class MonthlyListensRow:
    """Lightweight row for monthly listen counts."""

    month_start: datetime
    play_count: int


@dataclass
class DateRangeFilter:
    """Reusable date-time bounds for analytics queries.

    Semantics:
    - `start_inclusive`: include rows where occurred_at >= start
    - `end_exclusive`: include rows where occurred_at < end
    """

    start_inclusive: datetime | None = None
    end_exclusive: datetime | None = None


class AnalyticsRepository:
    """Encapsulates SQL queries for analytics endpoints."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_total_listening_events(self, *, date_range: DateRangeFilter | None = None) -> int:
        """Return total number of rows in `listening_events`."""

        statement = self._apply_date_range_filter(select(func.count(ListeningEvent.id)), date_range)
        return int(self.db.scalar(statement) or 0)

    def get_total_unique_artists(self, *, date_range: DateRangeFilter | None = None) -> int:
        """Return number of distinct normalized artist names in `listening_events`."""

        statement = self._apply_date_range_filter(
            select(func.count(distinct(ListeningEvent.artist_name))),
            date_range,
        )
        return int(self.db.scalar(statement) or 0)

    def get_total_unique_tracks(self, *, date_range: DateRangeFilter | None = None) -> int:
        """Return number of distinct artist+track pairs in `listening_events`.

        Why pair artist + track:
        track titles alone are ambiguous (`Intro`, `Home`, `Stay`, etc.), so we count
        unique combinations of artist and track name for a clearer metric.
        """

        composite_key = func.concat(
            ListeningEvent.artist_name,
            "||",
            ListeningEvent.track_name,
        )
        statement = self._apply_date_range_filter(
            select(func.count(distinct(composite_key))),
            date_range,
        )
        return int(self.db.scalar(statement) or 0)

    def get_top_artists_by_play_count(
        self,
        *,
        limit: int,
        date_range: DateRangeFilter | None = None,
    ) -> list[ArtistPlayCountRow]:
        """Return top artists ordered by play count descending."""

        statement = (
            select(
                ListeningEvent.artist_name.label("artist_name"),
                func.count(ListeningEvent.id).label("play_count"),
            )
            .group_by(ListeningEvent.artist_name)
            .order_by(desc("play_count"), ListeningEvent.artist_name.asc())
            .limit(limit)
        )
        statement = self._apply_date_range_filter(statement, date_range)
        rows = self.db.execute(statement).all()
        return [ArtistPlayCountRow(artist_name=row.artist_name, play_count=int(row.play_count)) for row in rows]

    def get_top_tracks_by_play_count(
        self,
        *,
        limit: int,
        date_range: DateRangeFilter | None = None,
    ) -> list[TrackPlayCountRow]:
        """Return top tracks ordered by play count descending."""

        statement = (
            select(
                ListeningEvent.artist_name.label("artist_name"),
                ListeningEvent.track_name.label("track_name"),
                func.count(ListeningEvent.id).label("play_count"),
            )
            .group_by(ListeningEvent.artist_name, ListeningEvent.track_name)
            .order_by(desc("play_count"), ListeningEvent.artist_name.asc(), ListeningEvent.track_name.asc())
            .limit(limit)
        )
        statement = self._apply_date_range_filter(statement, date_range)
        rows = self.db.execute(statement).all()
        return [
            TrackPlayCountRow(
                artist_name=row.artist_name,
                track_name=row.track_name,
                play_count=int(row.play_count),
            )
            for row in rows
        ]

    def get_monthly_listening_event_counts(
        self,
        *,
        date_range: DateRangeFilter | None = None,
    ) -> list[MonthlyListensRow]:
        """Return monthly listen counts grouped by month of `occurred_at`.

        We use Postgres `date_trunc('month', occurred_at)` so each row represents the
        first timestamp of that month in UTC, with an aggregated play count.
        """

        month_bucket = func.date_trunc("month", ListeningEvent.occurred_at)
        statement = (
            select(
                month_bucket.label("month_start"),
                func.count(ListeningEvent.id).label("play_count"),
            )
            .group_by(month_bucket)
            .order_by(month_bucket.asc())
        )
        statement = self._apply_date_range_filter(statement, date_range)
        rows = self.db.execute(statement).all()
        return [MonthlyListensRow(month_start=row.month_start, play_count=int(row.play_count)) for row in rows]

    def get_total_listening_events_in_window(
        self,
        *,
        start_inclusive: datetime,
        end_exclusive: datetime,
    ) -> int:
        """Return total listening events in a time window."""

        statement = (
            select(func.count(ListeningEvent.id))
            .where(ListeningEvent.occurred_at >= start_inclusive)
            .where(ListeningEvent.occurred_at < end_exclusive)
        )
        return int(self.db.scalar(statement) or 0)

    def get_artist_play_counts_in_window(
        self,
        *,
        start_inclusive: datetime,
        end_exclusive: datetime,
    ) -> list[ArtistPlayCountRow]:
        """Return artist play counts for a specific time window."""

        statement = (
            select(
                ListeningEvent.artist_name.label("artist_name"),
                func.count(ListeningEvent.id).label("play_count"),
            )
            .where(ListeningEvent.occurred_at >= start_inclusive)
            .where(ListeningEvent.occurred_at < end_exclusive)
            .group_by(ListeningEvent.artist_name)
            .order_by(desc("play_count"), ListeningEvent.artist_name.asc())
        )
        rows = self.db.execute(statement).all()
        return [ArtistPlayCountRow(artist_name=row.artist_name, play_count=int(row.play_count)) for row in rows]

    @staticmethod
    def _apply_date_range_filter(
        statement: Select[Any],
        date_range: DateRangeFilter | None,
    ) -> Select[Any]:
        """Apply consistent occurred_at filtering to analytics queries."""

        if date_range is None:
            return statement
        if date_range.start_inclusive is not None:
            statement = statement.where(ListeningEvent.occurred_at >= date_range.start_inclusive)
        if date_range.end_exclusive is not None:
            statement = statement.where(ListeningEvent.occurred_at < date_range.end_exclusive)
        return statement
