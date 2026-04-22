"""Sync state tracking for resumable source ingestion jobs."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SyncState(Base):
    """Tracks smart sync progress for one user and source."""

    __tablename__ = "sync_states"
    __table_args__ = (
        UniqueConstraint("user_id", "source", name="uq_sync_states_user_source"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    historical_sync_complete: Mapped[bool] = mapped_column(default=False, nullable=False)
    sync_status: Mapped[str] = mapped_column(String(32), default="idle", nullable=False)
    last_successful_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    latest_synced_scrobble_unix: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    oldest_synced_scrobble_unix: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    last_backfill_page_reached: Mapped[int] = mapped_column(default=0, nullable=False)
    last_error: Mapped[str | None] = mapped_column(String(2048), nullable=True)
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

