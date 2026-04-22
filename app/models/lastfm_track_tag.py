"""Last.fm track tag enrichment rows."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class LastfmTrackTag(Base):
    """Stores one tag score for a Last.fm track identifier."""

    __tablename__ = "lastfm_track_tags"
    __table_args__ = (
        UniqueConstraint(
            "lastfm_track_mbid",
            "track_name",
            "artist_name",
            "tag_name",
            name="uq_lastfm_track_tags_identity_tag",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    lastfm_track_mbid: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    track_name: Mapped[str] = mapped_column(String(512), nullable=False)
    artist_name: Mapped[str] = mapped_column(String(512), nullable=False)
    tag_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    tag_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="lastfm")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
