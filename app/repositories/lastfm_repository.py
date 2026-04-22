"""Repository for Last.fm smart sync persistence operations."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.listening_event import ListeningEvent
from app.models.raw_lastfm_scrobble import RawLastfmScrobble
from app.models.sync_state import SyncState


class LastfmRepository:
    """Encapsulates database operations used by Last.fm smart sync services."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_or_create_sync_state_for_update(self, *, user_id: str, source: str) -> SyncState:
        """Return sync state row with a DB lock to prevent concurrent syncs."""

        statement: Select[tuple[SyncState]] = (
            select(SyncState)
            .where(SyncState.user_id == user_id)
            .where(SyncState.source == source)
            .with_for_update()
        )
        existing = self.db.scalar(statement)
        if existing:
            return existing

        row = SyncState(
            user_id=user_id,
            source=source,
            historical_sync_complete=False,
            sync_status="idle",
            last_backfill_page_reached=0,
        )
        self.db.add(row)
        self.db.flush()
        return row

    def get_last_synced_unix(self, *, user_id: str, source: str) -> int | None:
        """Return maximum played_at_unix for user/source."""

        statement = (
            select(func.max(ListeningEvent.played_at_unix))
            .where(ListeningEvent.source == source)
            .where(ListeningEvent.source_user_id == user_id)
        )
        value = self.db.scalar(statement)
        return int(value) if value is not None else None

    def insert_raw_scrobble_if_new(
        self,
        *,
        lastfm_username: str,
        artist_name_raw: str | None,
        track_name_raw: str | None,
        album_name_raw: str | None,
        lastfm_track_mbid: str | None,
        lastfm_artist_mbid: str | None,
        scrobbled_at: datetime | None,
        payload_json: dict[str, Any],
    ) -> bool:
        """Insert one raw Last.fm record using additive idempotent semantics."""

        statement = (
            pg_insert(RawLastfmScrobble)
            .values(
                lastfm_username=lastfm_username,
                artist_name_raw=artist_name_raw,
                track_name_raw=track_name_raw,
                album_name_raw=album_name_raw,
                lastfm_track_mbid=lastfm_track_mbid,
                lastfm_artist_mbid=lastfm_artist_mbid,
                scrobbled_at=scrobbled_at,
                payload_json=payload_json,
            )
            .on_conflict_do_nothing(
                index_elements=[
                    RawLastfmScrobble.lastfm_username,
                    RawLastfmScrobble.scrobbled_at,
                    RawLastfmScrobble.artist_name_raw,
                    RawLastfmScrobble.track_name_raw,
                ]
            )
        )
        result = self.db.execute(statement)
        return bool(result.rowcount)

    def upsert_listening_event(
        self,
        *,
        source_user_id: str,
        played_at_unix: int,
        source: str,
        occurred_at: datetime,
        artist_name: str,
        track_name: str,
        album_name: str | None,
        raw_artist_name: str | None,
        raw_track_name: str | None,
        raw_album_name: str | None,
    ) -> bool:
        """Insert normalized listening event with conflict-safe dedupe."""

        statement = (
            pg_insert(ListeningEvent)
            .values(
                source=source,
                source_user_id=source_user_id,
                played_at_unix=played_at_unix,
                occurred_at=occurred_at,
                artist_name=artist_name,
                track_name=track_name,
                album_name=album_name,
                raw_artist_name=raw_artist_name,
                raw_track_name=raw_track_name,
                raw_album_name=raw_album_name,
                raw_scrobble_id=None,
            )
            .on_conflict_do_nothing(
                constraint="uq_listening_events_user_played_artist_track",
            )
        )
        result = self.db.execute(statement)
        return bool(result.rowcount)

    def mark_sync_running(self, state: SyncState) -> None:
        state.sync_status = "running"
        state.last_error = None
        self.db.flush()

    def mark_sync_failed(self, state: SyncState, *, error: str) -> None:
        state.sync_status = "failed"
        state.last_error = error[:2000]
        self.db.flush()

    def mark_sync_completed(
        self,
        state: SyncState,
        *,
        historical_sync_complete: bool | None = None,
        latest_synced_scrobble_unix: int | None = None,
        oldest_synced_scrobble_unix: int | None = None,
        last_backfill_page_reached: int | None = None,
    ) -> None:
        if historical_sync_complete is not None:
            state.historical_sync_complete = historical_sync_complete
        if latest_synced_scrobble_unix is not None:
            state.latest_synced_scrobble_unix = latest_synced_scrobble_unix
        if oldest_synced_scrobble_unix is not None:
            if state.oldest_synced_scrobble_unix is None:
                state.oldest_synced_scrobble_unix = oldest_synced_scrobble_unix
            else:
                state.oldest_synced_scrobble_unix = min(state.oldest_synced_scrobble_unix, oldest_synced_scrobble_unix)
        if last_backfill_page_reached is not None:
            state.last_backfill_page_reached = last_backfill_page_reached
        state.sync_status = "completed"
        state.last_error = None
        state.last_successful_sync_at = datetime.now(tz=timezone.utc)
        self.db.flush()
