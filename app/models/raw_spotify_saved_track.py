"""Raw payloads for Spotify saved tracks endpoint."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class RawSpotifySavedTrack(Base):
    """A raw row from `GET /me/tracks`."""

    __tablename__ = "raw_spotify_saved_tracks"
    __table_args__ = (
        UniqueConstraint(
            "spotify_user_id",
            "spotify_track_id",
            "saved_at",
            name="uq_raw_spotify_saved_tracks_user_track_saved_at",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    spotify_user_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    spotify_track_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    saved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
