"""Repository for Spotify ingestion persistence operations."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.canonical_artist import CanonicalArtist
from app.models.canonical_track import CanonicalTrack
from app.models.raw_spotify_artist import RawSpotifyArtist
from app.models.raw_spotify_recently_played import RawSpotifyRecentlyPlayed
from app.models.raw_spotify_saved_track import RawSpotifySavedTrack
from app.models.raw_spotify_track import RawSpotifyTrack


class SpotifyRepository:
    """Encapsulates persistence logic for Spotify ingestion."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def upsert_canonical_artist(
        self,
        *,
        source_artist_id: str,
        name: str,
        genres_csv: str | None = None,
        popularity: int | None = None,
    ) -> CanonicalArtist:
        """Create or update a canonical artist keyed by source artist id."""

        statement = (
            select(CanonicalArtist)
            .where(CanonicalArtist.source == "spotify")
            .where(CanonicalArtist.source_artist_id == source_artist_id)
        )
        existing = self.db.scalar(statement)
        if existing:
            existing.name = name
            existing.genres_csv = genres_csv
            existing.popularity = popularity
            return existing

        row = CanonicalArtist(
            source="spotify",
            source_artist_id=source_artist_id,
            name=name,
            genres_csv=genres_csv,
            popularity=popularity,
        )
        self.db.add(row)
        self.db.flush()
        return row

    def upsert_canonical_track(
        self,
        *,
        source_track_id: str,
        name: str,
        canonical_artist_id: int | None,
        album_name: str | None = None,
        duration_ms: int | None = None,
        popularity: int | None = None,
        explicit: bool | None = None,
    ) -> CanonicalTrack:
        """Create or update a canonical track keyed by source track id."""

        statement = (
            select(CanonicalTrack)
            .where(CanonicalTrack.source == "spotify")
            .where(CanonicalTrack.source_track_id == source_track_id)
        )
        existing = self.db.scalar(statement)
        if existing:
            existing.name = name
            existing.canonical_artist_id = canonical_artist_id
            existing.album_name = album_name
            existing.duration_ms = duration_ms
            existing.popularity = popularity
            existing.explicit = explicit
            return existing

        row = CanonicalTrack(
            source="spotify",
            source_track_id=source_track_id,
            name=name,
            canonical_artist_id=canonical_artist_id,
            album_name=album_name,
            duration_ms=duration_ms,
            popularity=popularity,
            explicit=explicit,
        )
        self.db.add(row)
        self.db.flush()
        return row

    def insert_raw_top_track(
        self,
        *,
        spotify_user_id: str | None,
        spotify_track_id: str,
        payload_json: dict,
    ) -> tuple[RawSpotifyTrack, bool]:
        """Insert a raw Spotify top-track row if it does not already exist."""

        statement = (
            select(RawSpotifyTrack)
            .where(RawSpotifyTrack.spotify_user_id == spotify_user_id)
            .where(RawSpotifyTrack.spotify_track_id == spotify_track_id)
            .where(RawSpotifyTrack.source_endpoint == "top_tracks")
        )
        existing = self.db.scalar(statement)
        if existing:
            return existing, False

        row = RawSpotifyTrack(
            spotify_user_id=spotify_user_id,
            spotify_track_id=spotify_track_id,
            source_endpoint="top_tracks",
            payload_json=payload_json,
        )
        self.db.add(row)
        self.db.flush()
        return row, True

    def insert_raw_top_artist(
        self,
        *,
        spotify_user_id: str | None,
        spotify_artist_id: str,
        payload_json: dict,
    ) -> tuple[RawSpotifyArtist, bool]:
        """Insert a raw Spotify top-artist row if it does not already exist."""

        statement = (
            select(RawSpotifyArtist)
            .where(RawSpotifyArtist.spotify_user_id == spotify_user_id)
            .where(RawSpotifyArtist.spotify_artist_id == spotify_artist_id)
            .where(RawSpotifyArtist.source_endpoint == "top_artists")
        )
        existing = self.db.scalar(statement)
        if existing:
            return existing, False

        row = RawSpotifyArtist(
            spotify_user_id=spotify_user_id,
            spotify_artist_id=spotify_artist_id,
            source_endpoint="top_artists",
            payload_json=payload_json,
        )
        self.db.add(row)
        self.db.flush()
        return row, True

    def insert_raw_saved_track(
        self,
        *,
        spotify_user_id: str | None,
        spotify_track_id: str,
        saved_at: datetime | None,
        payload_json: dict,
    ) -> tuple[RawSpotifySavedTrack, bool]:
        """Insert one raw row from Spotify saved tracks endpoint."""

        statement = (
            select(RawSpotifySavedTrack)
            .where(RawSpotifySavedTrack.spotify_user_id == spotify_user_id)
            .where(RawSpotifySavedTrack.spotify_track_id == spotify_track_id)
            .where(RawSpotifySavedTrack.saved_at == saved_at)
        )
        existing = self.db.scalar(statement)
        if existing:
            return existing, False

        row = RawSpotifySavedTrack(
            spotify_user_id=spotify_user_id,
            spotify_track_id=spotify_track_id,
            saved_at=saved_at,
            payload_json=payload_json,
        )
        self.db.add(row)
        self.db.flush()
        return row, True

    def insert_raw_recently_played(
        self,
        *,
        spotify_user_id: str | None,
        spotify_track_id: str,
        played_at: datetime | None,
        payload_json: dict,
    ) -> tuple[RawSpotifyRecentlyPlayed, bool]:
        """Insert one raw row from Spotify recently played endpoint."""

        statement = (
            select(RawSpotifyRecentlyPlayed)
            .where(RawSpotifyRecentlyPlayed.spotify_user_id == spotify_user_id)
            .where(RawSpotifyRecentlyPlayed.spotify_track_id == spotify_track_id)
            .where(RawSpotifyRecentlyPlayed.played_at == played_at)
        )
        existing = self.db.scalar(statement)
        if existing:
            return existing, False

        row = RawSpotifyRecentlyPlayed(
            spotify_user_id=spotify_user_id,
            spotify_track_id=spotify_track_id,
            played_at=played_at,
            payload_json=payload_json,
        )
        self.db.add(row)
        self.db.flush()
        return row, True
