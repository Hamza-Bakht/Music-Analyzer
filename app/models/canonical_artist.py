"""Canonical artist record used for analytics enrichment."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class CanonicalArtist(Base):
    """A source-anchored artist identity used across ingestion pipelines."""

    __tablename__ = "canonical_artists"
    __table_args__ = (
        UniqueConstraint("source", "source_artist_id", name="uq_canonical_artists_source_source_artist_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    source_artist_id: Mapped[str] = mapped_column(String(128), nullable=False)
    name: Mapped[str] = mapped_column(String(512), nullable=False)
    genres_csv: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    popularity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
