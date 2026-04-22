"""Repository methods for optional Last.fm tag enrichment."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.lastfm_album_tag import LastfmAlbumTag
from app.models.lastfm_track_tag import LastfmTrackTag
from app.models.listening_event import ListeningEvent


class LastfmEnrichmentRepository:
    """Owns persistence/query logic for Last.fm tag enrichment tables."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_distinct_lastfm_tracks_for_enrichment(self, *, limit: int) -> list[tuple[str | None, str, str, str | None]]:
        """Return distinct Last.fm track identities from `listening_events`."""

        statement = (
            select(
                ListeningEvent.raw_track_name,
                ListeningEvent.raw_artist_name,
                ListeningEvent.track_name,
                ListeningEvent.raw_album_name,
            )
            .where(ListeningEvent.source == "lastfm")
            .where(ListeningEvent.raw_track_name.is_not(None))
            .where(ListeningEvent.raw_artist_name.is_not(None))
            .distinct()
            .limit(limit)
        )
        rows = self.db.execute(statement).all()
        return [
            (None, row.raw_track_name, row.raw_artist_name, row.raw_album_name)  # MBID not linked yet in listening_events.
            for row in rows
        ]

    def upsert_track_tag(
        self,
        *,
        lastfm_track_mbid: str | None,
        track_name: str,
        artist_name: str,
        tag_name: str,
        tag_count: int | None,
    ) -> LastfmTrackTag:
        """Upsert one track tag row keyed by track identity + tag."""

        statement = (
            select(LastfmTrackTag)
            .where(LastfmTrackTag.lastfm_track_mbid == lastfm_track_mbid)
            .where(LastfmTrackTag.track_name == track_name)
            .where(LastfmTrackTag.artist_name == artist_name)
            .where(LastfmTrackTag.tag_name == tag_name)
        )
        existing = self.db.scalar(statement)
        if existing:
            existing.tag_count = tag_count
            return existing

        row = LastfmTrackTag(
            lastfm_track_mbid=lastfm_track_mbid,
            track_name=track_name,
            artist_name=artist_name,
            tag_name=tag_name,
            tag_count=tag_count,
            source="lastfm",
        )
        self.db.add(row)
        self.db.flush()
        return row

    def upsert_album_tag(
        self,
        *,
        album_name: str,
        artist_name: str,
        tag_name: str,
        tag_count: int | None,
    ) -> LastfmAlbumTag:
        """Upsert one album tag row keyed by album identity + tag."""

        statement = (
            select(LastfmAlbumTag)
            .where(LastfmAlbumTag.album_name == album_name)
            .where(LastfmAlbumTag.artist_name == artist_name)
            .where(LastfmAlbumTag.tag_name == tag_name)
        )
        existing = self.db.scalar(statement)
        if existing:
            existing.tag_count = tag_count
            return existing

        row = LastfmAlbumTag(
            album_name=album_name,
            artist_name=artist_name,
            tag_name=tag_name,
            tag_count=tag_count,
            source="lastfm",
        )
        self.db.add(row)
        self.db.flush()
        return row
