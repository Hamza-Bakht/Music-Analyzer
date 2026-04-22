"""Raw Spotify artist payloads for ingestion traceability."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class RawSpotifyArtist(Base):
    """A raw artist object captured from Spotify APIs."""

    __tablename__ = "raw_spotify_artists"
    __table_args__ = (
        UniqueConstraint(
            "spotify_user_id",
            "spotify_artist_id",
            "source_endpoint",
            name="uq_raw_spotify_artists_user_artist_endpoint",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    spotify_user_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    spotify_artist_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    source_endpoint: Mapped[str] = mapped_column(String(64), nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
