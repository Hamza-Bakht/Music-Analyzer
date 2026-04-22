"""Raw Spotify top-track payloads for traceability and reprocessing.

This table stores the full track object exactly as Spotify returns it, plus a few
denormalized columns for simple filtering and deduplication.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class RawSpotifyTrack(Base):
    """A raw track record captured from Spotify APIs."""

    __tablename__ = "raw_spotify_tracks"
    __table_args__ = (
        UniqueConstraint(
            "spotify_user_id",
            "spotify_track_id",
            "source_endpoint",
            name="uq_raw_spotify_tracks_user_track_endpoint",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    spotify_user_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    spotify_track_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    source_endpoint: Mapped[str] = mapped_column(String(64), nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
