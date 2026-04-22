"""ORM mapping for the ``raw_lastfm_scrobbles`` table.

This table stores *verbatim* Last.fm scrobble payloads (typically JSON) as they were
returned by the Last.fm API or export. Keeping a raw copy is useful for auditing,
re-processing if parsing rules change, and debugging mismatches with normalized data.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class RawLastfmScrobble(Base):
    """One ingested Last.fm scrobble document with explicit extracted fields."""

    __tablename__ = "raw_lastfm_scrobbles"
    __table_args__ = (
        UniqueConstraint(
            "lastfm_username",
            "scrobbled_at",
            "artist_name_raw",
            "track_name_raw",
            name="uq_raw_lastfm_scrobbles_user_time_artist_track",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Last.fm username the scrobble belongs to (denormalized for querying without JSON).
    lastfm_username: Mapped[str] = mapped_column(String(255), index=True)

    # Source fields requested in the project brief.
    artist_name_raw: Mapped[str | None] = mapped_column(String(512), nullable=True)
    track_name_raw: Mapped[str | None] = mapped_column(String(512), nullable=True)
    album_name_raw: Mapped[str | None] = mapped_column(String(512), nullable=True)
    lastfm_track_mbid: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    lastfm_artist_mbid: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    # When our system first stored this row (database clock, UTC).
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # When Last.fm says the track was played, if we can extract a single instant.
    # Nullable because some ingestion paths may only have raw text dates at first.
    scrobbled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )

    # Full Last.fm track/scrobble structure as returned by the API (flexible schema).
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)

    listening_events: Mapped[list["ListeningEvent"]] = relationship(
        back_populates="raw_scrobble",
    )
