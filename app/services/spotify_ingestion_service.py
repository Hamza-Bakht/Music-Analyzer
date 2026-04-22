"""Spotify ingestion orchestration with explicit enrichment steps."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.clients.spotify_client import SpotifyClient
from app.repositories.spotify_repository import SpotifyRepository
from app.services.spotify_oauth_service import SpotifyOAuthService


@dataclass
class SpotifySyncSummary:
    """Summary returned by Spotify sync calls."""

    top_tracks_fetched: int = 0
    top_artists_fetched: int = 0
    saved_tracks_fetched: int = 0
    recently_played_fetched: int = 0
    raw_top_tracks_created: int = 0
    raw_top_tracks_skipped_duplicates: int = 0
    raw_top_artists_created: int = 0
    raw_top_artists_skipped_duplicates: int = 0
    raw_saved_tracks_created: int = 0
    raw_saved_tracks_skipped_duplicates: int = 0
    raw_recently_played_created: int = 0
    raw_recently_played_skipped_duplicates: int = 0
    canonical_artists_upserted: int = 0
    canonical_tracks_upserted: int = 0


class SpotifyIngestionService:
    """Orchestrates Spotify client calls and persistence."""

    def __init__(self, db: Session, client: SpotifyClient) -> None:
        self._repo = SpotifyRepository(db)
        self._db = db
        self._client = client

    @classmethod
    def from_stored_oauth(cls, db: Session) -> "SpotifyIngestionService":
        """Create service using locally stored OAuth token (refreshing if needed)."""

        oauth_service = SpotifyOAuthService(db)
        access_token = oauth_service.get_valid_access_token()
        client = SpotifyClient(access_token=access_token)
        return cls(db, client=client)

    def sync_all(
        self,
        *,
        limit: int = 20,
        time_range: str = "medium_term",
    ) -> SpotifySyncSummary:
        """Sync top tracks/artists, saved tracks, and recently played payloads."""

        profile = self._client.get_current_user_profile()
        user_id = profile.get("id")
        summary = SpotifySyncSummary()

        self._ingest_top_tracks(user_id=user_id, limit=limit, time_range=time_range, summary=summary)
        self._ingest_top_artists(user_id=user_id, limit=limit, time_range=time_range, summary=summary)
        self._ingest_saved_tracks(user_id=user_id, limit=limit, summary=summary)
        self._ingest_recently_played(user_id=user_id, limit=limit, summary=summary)

        self._db.commit()
        return summary

    def _ingest_top_tracks(
        self,
        *,
        user_id: str | None,
        limit: int,
        time_range: str,
        summary: SpotifySyncSummary,
    ) -> None:
        payload = self._client.get_top_tracks(limit=limit, time_range=time_range)
        items = payload.get("items", [])
        summary.top_tracks_fetched = len(items)

        for item in items:
            track_id = item.get("id")
            if not track_id:
                continue

            _, created = self._repo.insert_raw_top_track(
                spotify_user_id=user_id,
                spotify_track_id=track_id,
                payload_json=item,
            )
            if created:
                summary.raw_top_tracks_created += 1
            else:
                summary.raw_top_tracks_skipped_duplicates += 1

            self._upsert_track_and_primary_artist(track_payload=item, summary=summary)

    def _ingest_top_artists(
        self,
        *,
        user_id: str | None,
        limit: int,
        time_range: str,
        summary: SpotifySyncSummary,
    ) -> None:
        payload = self._client.get_top_artists(limit=limit, time_range=time_range)
        items = payload.get("items", [])
        summary.top_artists_fetched = len(items)

        for item in items:
            artist_id = self._clean_text(item.get("id"))
            artist_name = self._clean_text(item.get("name"))
            if not artist_id or not artist_name:
                continue

            _, created = self._repo.insert_raw_top_artist(
                spotify_user_id=user_id,
                spotify_artist_id=artist_id,
                payload_json=item,
            )
            if created:
                summary.raw_top_artists_created += 1
            else:
                summary.raw_top_artists_skipped_duplicates += 1

            self._repo.upsert_canonical_artist(
                source_artist_id=artist_id,
                name=artist_name,
                genres_csv=self._genres_to_csv(item.get("genres")),
                popularity=self._to_int(item.get("popularity")),
            )
            summary.canonical_artists_upserted += 1

    def _ingest_saved_tracks(
        self,
        *,
        user_id: str | None,
        limit: int,
        summary: SpotifySyncSummary,
    ) -> None:
        payload = self._client.get_saved_tracks(limit=limit, offset=0)
        items = payload.get("items", [])
        summary.saved_tracks_fetched = len(items)

        for item in items:
            track_payload = item.get("track") if isinstance(item, dict) else None
            if not isinstance(track_payload, dict):
                continue

            track_id = self._clean_text(track_payload.get("id"))
            if not track_id:
                continue

            _, created = self._repo.insert_raw_saved_track(
                spotify_user_id=user_id,
                spotify_track_id=track_id,
                saved_at=self._parse_iso_datetime(self._clean_text(item.get("added_at"))),
                payload_json=item,
            )
            if created:
                summary.raw_saved_tracks_created += 1
            else:
                summary.raw_saved_tracks_skipped_duplicates += 1

            self._upsert_track_and_primary_artist(track_payload=track_payload, summary=summary)

    def _ingest_recently_played(
        self,
        *,
        user_id: str | None,
        limit: int,
        summary: SpotifySyncSummary,
    ) -> None:
        payload = self._client.get_recently_played(limit=limit)
        items = payload.get("items", [])
        summary.recently_played_fetched = len(items)

        for item in items:
            track_payload = item.get("track") if isinstance(item, dict) else None
            if not isinstance(track_payload, dict):
                continue

            track_id = self._clean_text(track_payload.get("id"))
            if not track_id:
                continue

            _, created = self._repo.insert_raw_recently_played(
                spotify_user_id=user_id,
                spotify_track_id=track_id,
                played_at=self._parse_iso_datetime(self._clean_text(item.get("played_at"))),
                payload_json=item,
            )
            if created:
                summary.raw_recently_played_created += 1
            else:
                summary.raw_recently_played_skipped_duplicates += 1

            self._upsert_track_and_primary_artist(track_payload=track_payload, summary=summary)

    def _upsert_track_and_primary_artist(
        self,
        *,
        track_payload: dict[str, Any],
        summary: SpotifySyncSummary,
    ) -> None:
        artist_id, artist_name, genres_csv, artist_popularity = self._extract_primary_artist(track_payload)
        canonical_artist_id: int | None = None
        if artist_id and artist_name:
            canonical_artist = self._repo.upsert_canonical_artist(
                source_artist_id=artist_id,
                name=artist_name,
                genres_csv=genres_csv,
                popularity=artist_popularity,
            )
            canonical_artist_id = canonical_artist.id
            summary.canonical_artists_upserted += 1

        track_id = self._clean_text(track_payload.get("id"))
        track_name = self._clean_text(track_payload.get("name"))
        if track_id and track_name:
            album_payload = track_payload.get("album") or {}
            album_name = self._clean_text(album_payload.get("name"))
            self._repo.upsert_canonical_track(
                source_track_id=track_id,
                name=track_name,
                canonical_artist_id=canonical_artist_id,
                album_name=album_name,
                duration_ms=self._to_int(track_payload.get("duration_ms")),
                popularity=self._to_int(track_payload.get("popularity")),
                explicit=self._to_bool(track_payload.get("explicit")),
            )
            summary.canonical_tracks_upserted += 1

    @staticmethod
    def _extract_primary_artist(
        track_payload: dict[str, Any]
    ) -> tuple[str | None, str | None, str | None, int | None]:
        artists = track_payload.get("artists")
        if not isinstance(artists, list) or not artists:
            return None, None, None, None

        first_artist = artists[0] or {}
        artist_id = SpotifyIngestionService._clean_text(first_artist.get("id"))
        artist_name = SpotifyIngestionService._clean_text(first_artist.get("name"))
        genres_csv = SpotifyIngestionService._genres_to_csv(first_artist.get("genres"))
        artist_popularity = SpotifyIngestionService._to_int(first_artist.get("popularity"))
        return artist_id, artist_name, genres_csv, artist_popularity

    @staticmethod
    def _clean_text(value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @staticmethod
    def _genres_to_csv(value: Any) -> str | None:
        if not isinstance(value, list):
            return None
        cleaned = [str(item).strip() for item in value if str(item).strip()]
        if not cleaned:
            return None
        return ", ".join(cleaned)

    @staticmethod
    def _to_int(value: Any) -> int | None:
        if value is None:
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _to_bool(value: Any) -> bool | None:
        if isinstance(value, bool):
            return value
        return None

    @staticmethod
    def _parse_iso_datetime(value: str | None) -> datetime | None:
        if not value:
            return None
        try:
            # Spotify timestamps usually end with "Z"; normalize for fromisoformat.
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
