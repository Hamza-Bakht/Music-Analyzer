"""Smart Last.fm sync orchestration with full-backfill + incremental modes."""

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.clients.lastfm_client import LastfmClient
from app.core.config import get_settings
from app.repositories.lastfm_repository import LastfmRepository


@dataclass
class LastfmSyncSummary:
    """Summary returned by smart Last.fm sync calls."""

    user: str = ""
    mode: str = ""
    sync_status: str = ""
    pages_processed: int = 0
    fetched: int = 0
    raw_created: int = 0
    events_created: int = 0
    events_skipped_duplicates: int = 0
    events_skipped_missing_date: int = 0
    events_skipped_missing_required_names: int = 0
    historical_sync_complete: bool = False
    latest_synced_scrobble_unix: int | None = None
    oldest_synced_scrobble_unix: int | None = None
    last_backfill_page_reached: int = 0
    last_error: str | None = None


class LastfmIngestionService:
    """Coordinates Last.fm ingestion with resumable full and incremental sync."""

    PAGE_LIMIT = 200
    INCREMENTAL_OVERLAP_SECONDS = 300
    MAX_API_RETRIES = 3

    def __init__(self, db: Session, client: LastfmClient | None = None) -> None:
        self._repo = LastfmRepository(db)
        self._db = db
        self._client = client or LastfmClient()
        self._last_api_call_monotonic: float | None = None
        settings = get_settings()
        self._min_request_interval_seconds = max(0.0, float(settings.lastfm_min_request_interval_seconds))

    def sync_smart(self, *, user: str) -> LastfmSyncSummary:
        """Run full history sync once, then incremental sync on future runs."""

        state = self._repo.get_or_create_sync_state_for_update(user_id=user, source="lastfm")
        if state.sync_status == "running":
            raise ValueError(f"Sync already running for user '{user}'. Please wait for it to finish.")

        self._repo.mark_sync_running(state)
        self._db.commit()

        try:
            if not state.historical_sync_complete:
                summary = self.sync_full_history(user=user, start_page=state.last_backfill_page_reached + 1)
                self._repo.mark_sync_completed(
                    state,
                    historical_sync_complete=True,
                    latest_synced_scrobble_unix=summary.latest_synced_scrobble_unix,
                    oldest_synced_scrobble_unix=summary.oldest_synced_scrobble_unix,
                    last_backfill_page_reached=summary.last_backfill_page_reached,
                )
                self._db.commit()
                summary.historical_sync_complete = True
                summary.sync_status = "completed"
                return summary

            summary = self.sync_incremental(user=user, latest_synced_unix=state.latest_synced_scrobble_unix)
            self._repo.mark_sync_completed(
                state,
                historical_sync_complete=True,
                latest_synced_scrobble_unix=summary.latest_synced_scrobble_unix or state.latest_synced_scrobble_unix,
                oldest_synced_scrobble_unix=summary.oldest_synced_scrobble_unix or state.oldest_synced_scrobble_unix,
            )
            self._db.commit()
            summary.historical_sync_complete = True
            summary.last_backfill_page_reached = state.last_backfill_page_reached
            summary.sync_status = "completed"
            return summary
        except Exception as exc:  # noqa: BLE001
            # Best-effort state update so resume is possible after failures.
            self._db.rollback()
            state = self._repo.get_or_create_sync_state_for_update(user_id=user, source="lastfm")
            self._repo.mark_sync_failed(state, error=str(exc))
            self._db.commit()
            raise

    def sync_full_history(self, *, user: str, start_page: int = 1) -> LastfmSyncSummary:
        """Backfill all historical scrobbles page by page."""

        summary = LastfmSyncSummary(user=user, mode="full_backfill", sync_status="running")
        page = max(1, start_page)

        while True:
            payload = self.fetch_lastfm_recent_tracks(user=user, limit=self.PAGE_LIMIT, page=page)
            tracks = self._extract_tracks(payload)
            if not tracks:
                break

            page_summary = self.upsert_listening_events(user=user, raw_tracks=tracks)
            self._merge_summary(summary, page_summary)
            summary.pages_processed += 1
            summary.last_backfill_page_reached = page

            # Persist each successful page so failed backfills can resume.
            state = self._repo.get_or_create_sync_state_for_update(user_id=user, source="lastfm")
            self._repo.mark_sync_completed(
                state,
                historical_sync_complete=False,
                latest_synced_scrobble_unix=summary.latest_synced_scrobble_unix,
                oldest_synced_scrobble_unix=summary.oldest_synced_scrobble_unix,
                last_backfill_page_reached=page,
            )
            state.sync_status = "running"
            self._db.commit()

            page += 1

        return summary

    def sync_incremental(self, *, user: str, latest_synced_unix: int | None) -> LastfmSyncSummary:
        """Fetch only new scrobbles since last sync, using overlap buffer."""

        summary = LastfmSyncSummary(user=user, mode="incremental", sync_status="running")
        since_unix = None
        if latest_synced_unix is not None:
            since_unix = max(0, latest_synced_unix - self.INCREMENTAL_OVERLAP_SECONDS)

        page = 1
        while True:
            payload = self.fetch_lastfm_recent_tracks(
                user=user,
                limit=self.PAGE_LIMIT,
                page=page,
                from_unix=since_unix,
            )
            tracks = self._extract_tracks(payload)
            if not tracks:
                break

            page_summary = self.upsert_listening_events(user=user, raw_tracks=tracks)
            self._merge_summary(summary, page_summary)
            summary.pages_processed += 1
            page += 1

        return summary

    def fetch_lastfm_recent_tracks(
        self,
        *,
        user: str,
        limit: int,
        page: int,
        from_unix: int | None = None,
    ) -> dict[str, Any]:
        """Fetch one page from Last.fm with retry/backoff for transient failures."""

        delay_seconds = 0.75
        for attempt in range(1, self.MAX_API_RETRIES + 1):
            try:
                self._enforce_min_request_interval()
                return self._client.get_recent_tracks(
                    user=user,
                    limit=limit,
                    page=page,
                    from_unix=from_unix,
                )
            except Exception:  # noqa: BLE001
                if attempt >= self.MAX_API_RETRIES:
                    raise
                time.sleep(delay_seconds)
                delay_seconds *= 2

        raise RuntimeError("Unreachable retry loop.")

    def _enforce_min_request_interval(self) -> None:
        """Sleep briefly between calls to avoid aggressive request bursts."""

        if self._min_request_interval_seconds <= 0:
            return
        now = time.monotonic()
        if self._last_api_call_monotonic is not None:
            elapsed = now - self._last_api_call_monotonic
            remaining = self._min_request_interval_seconds - elapsed
            if remaining > 0:
                time.sleep(remaining)
        self._last_api_call_monotonic = time.monotonic()

    def normalize_track(self, track: dict[str, Any]) -> dict[str, Any] | None:
        """Normalize one Last.fm track payload.

        Returns `None` for now-playing items or malformed rows lacking timestamps.
        """

        is_now_playing = str(((track.get("@attr") or {}).get("nowplaying") or "")).lower() == "true"
        normalized_track = self._normalize_track(track)
        if is_now_playing and normalized_track["scrobbled_at"] is None:
            return None
        if normalized_track["scrobbled_at"] is None:
            return None
        return normalized_track

    def upsert_listening_events(self, *, user: str, raw_tracks: list[dict[str, Any]]) -> LastfmSyncSummary:
        """Upsert raw + normalized scrobbles with idempotent conflict handling."""

        summary = LastfmSyncSummary(user=user)
        for track in raw_tracks:
            summary.fetched += 1
            normalized_track = self.normalize_track(track)
            if normalized_track is None:
                summary.events_skipped_missing_date += 1
                continue

            artist_name_for_event = normalized_track["artist_name_raw"]
            track_name_for_event = normalized_track["track_name_raw"]
            if not artist_name_for_event or not track_name_for_event:
                summary.events_skipped_missing_required_names += 1
                continue

            raw_created = self._repo.insert_raw_scrobble_if_new(
                lastfm_username=user,
                artist_name_raw=normalized_track["artist_name_raw"],
                track_name_raw=normalized_track["track_name_raw"],
                album_name_raw=normalized_track["album_name_raw"],
                lastfm_track_mbid=normalized_track["lastfm_track_mbid"],
                lastfm_artist_mbid=normalized_track["lastfm_artist_mbid"],
                scrobbled_at=normalized_track["scrobbled_at"],
                payload_json=track,
            )
            if raw_created:
                summary.raw_created += 1

            played_at_unix = int(normalized_track["scrobbled_at"].timestamp())
            inserted = self._repo.upsert_listening_event(
                source_user_id=user,
                played_at_unix=played_at_unix,
                source="lastfm",
                occurred_at=normalized_track["scrobbled_at"],
                artist_name=artist_name_for_event,
                track_name=track_name_for_event,
                album_name=normalized_track["album_name_raw"],
                raw_artist_name=normalized_track["artist_name_raw"],
                raw_track_name=normalized_track["track_name_raw"],
                raw_album_name=normalized_track["album_name_raw"],
            )
            if inserted:
                summary.events_created += 1
                summary.latest_synced_scrobble_unix = max(
                    summary.latest_synced_scrobble_unix or played_at_unix,
                    played_at_unix,
                )
                summary.oldest_synced_scrobble_unix = min(
                    summary.oldest_synced_scrobble_unix or played_at_unix,
                    played_at_unix,
                )
            else:
                summary.events_skipped_duplicates += 1

        self._db.commit()
        return summary

    @staticmethod
    def resolve_sync_user(*, query_user: str | None, default_user: str | None) -> str:
        """Resolve the Last.fm username used for sync.

        Priority:
        1) explicit `user` query param
        2) `LASTFM_USERNAME` from environment settings
        """

        explicit = LastfmIngestionService._clean_text(query_user)
        if explicit:
            return explicit

        fallback = LastfmIngestionService._clean_text(default_user)
        if fallback:
            return fallback

        raise ValueError(
            "No Last.fm username provided. Pass ?user=YOUR_LASTFM_USER or set LASTFM_USERNAME in .env."
        )

    @staticmethod
    def _normalize_track(track: dict[str, Any]) -> dict[str, Any]:
        """Map Last.fm fields explicitly and convert empty strings to None."""

        artist = track.get("artist") or {}
        album = track.get("album") or {}
        date = track.get("date") or {}

        artist_name_raw = LastfmIngestionService._clean_text(artist.get("#text"))
        track_name_raw = LastfmIngestionService._clean_text(track.get("name"))
        album_name_raw = LastfmIngestionService._clean_text(album.get("#text"))
        lastfm_track_mbid = LastfmIngestionService._clean_text(track.get("mbid"))
        lastfm_artist_mbid = LastfmIngestionService._clean_text(artist.get("mbid"))

        uts_raw = LastfmIngestionService._clean_text(date.get("uts"))
        scrobbled_at = LastfmIngestionService._parse_uts_to_utc(uts_raw)

        return {
            "artist_name_raw": artist_name_raw,
            "track_name_raw": track_name_raw,
            "album_name_raw": album_name_raw,
            "lastfm_track_mbid": lastfm_track_mbid,
            "lastfm_artist_mbid": lastfm_artist_mbid,
            "scrobbled_at": scrobbled_at,
        }

    @staticmethod
    def _clean_text(value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @staticmethod
    def _parse_uts_to_utc(uts: str | None) -> datetime | None:
        if not uts:
            return None
        try:
            return datetime.fromtimestamp(int(uts), tz=timezone.utc)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _extract_tracks(payload: dict[str, Any]) -> list[dict[str, Any]]:
        tracks = payload.get("recenttracks", {}).get("track", [])
        if isinstance(tracks, dict):
            return [tracks]
        if not isinstance(tracks, list):
            return []
        return tracks

    @staticmethod
    def _merge_summary(target: LastfmSyncSummary, page_summary: LastfmSyncSummary) -> None:
        target.fetched += page_summary.fetched
        target.raw_created += page_summary.raw_created
        target.events_created += page_summary.events_created
        target.events_skipped_duplicates += page_summary.events_skipped_duplicates
        target.events_skipped_missing_date += page_summary.events_skipped_missing_date
        target.events_skipped_missing_required_names += page_summary.events_skipped_missing_required_names

        if page_summary.latest_synced_scrobble_unix is not None:
            target.latest_synced_scrobble_unix = max(
                target.latest_synced_scrobble_unix or page_summary.latest_synced_scrobble_unix,
                page_summary.latest_synced_scrobble_unix,
            )
        if page_summary.oldest_synced_scrobble_unix is not None:
            target.oldest_synced_scrobble_unix = min(
                target.oldest_synced_scrobble_unix or page_summary.oldest_synced_scrobble_unix,
                page_summary.oldest_synced_scrobble_unix,
            )
