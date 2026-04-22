"""ORM mapping for the ``listening_events`` table.

This table stores a *normalized* listen suitable for analytics: stable column names,
types you can filter on, and (optionally) a foreign key back to the raw scrobble that
produced it.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ListeningEvent(Base):
    """A single logical listen in our domain model."""

    __tablename__ = "listening_events"
    __table_args__ = (
        UniqueConstraint(
            "source_user_id",
            "played_at_unix",
            "artist_name",
            "track_name",
            name="uq_listening_events_user_played_artist_track",
        ),
        UniqueConstraint(
            "source",
            "raw_artist_name",
            "raw_track_name",
            "occurred_at",
            name="uq_listening_events_source_raw_names_occurred_at",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    source_user_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    played_at_unix: Mapped[int | None] = mapped_column(BigInteger, nullable=True, index=True)

    # When the user actually listened (business timestamp, stored in UTC).
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    # When this row was written to our database (audit / ordering of ingestion).
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    artist_name: Mapped[str] = mapped_column(String(512), nullable=False)
    track_name: Mapped[str] = mapped_column(String(512), nullable=False)
    album_name: Mapped[str | None] = mapped_column(String(512), nullable=True)
    raw_artist_name: Mapped[str | None] = mapped_column(String(512), nullable=True)
    raw_track_name: Mapped[str | None] = mapped_column(String(512), nullable=True)
    raw_album_name: Mapped[str | None] = mapped_column(String(512), nullable=True)

    # Optional provenance link: which raw scrobble this event was derived from.
    raw_scrobble_id: Mapped[int | None] = mapped_column(
        ForeignKey("raw_lastfm_scrobbles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    raw_scrobble: Mapped["RawLastfmScrobble | None"] = relationship(
        back_populates="listening_events",
    )
