"""add_lastfm_smart_sync_state_and_keys

Revision ID: 2c6f4a9b3e21
Revises: 9f4b7f5fd201
Create Date: 2026-04-22 15:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "2c6f4a9b3e21"
down_revision: Union[str, None] = "9f4b7f5fd201"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add sync state table and idempotent keys for Last.fm smart sync."""

    op.add_column("listening_events", sa.Column("source_user_id", sa.String(length=255), nullable=True))
    op.add_column("listening_events", sa.Column("played_at_unix", sa.BigInteger(), nullable=True))

    # One-time backfill for existing rows so dedupe key can be applied safely.
    op.execute(
        sa.text(
            """
            UPDATE listening_events AS le
            SET
                source_user_id = COALESCE(
                    (
                        SELECT rls.lastfm_username
                        FROM raw_lastfm_scrobbles rls
                        WHERE rls.id = le.raw_scrobble_id
                    ),
                    CASE WHEN le.source = 'lastfm' THEN 'lastfm_unknown' ELSE le.source || '_unknown' END
                ),
                played_at_unix = EXTRACT(EPOCH FROM le.occurred_at)::bigint
            WHERE le.source_user_id IS NULL OR le.played_at_unix IS NULL
            """
        )
    )

    # One-time dedupe cleanup before creating unique constraints.
    op.execute(
        sa.text(
            """
            DELETE FROM listening_events le
            USING (
                SELECT id
                FROM (
                    SELECT
                        id,
                        ROW_NUMBER() OVER (
                            PARTITION BY source_user_id, played_at_unix, artist_name, track_name
                            ORDER BY id
                        ) AS rn
                    FROM listening_events
                ) ranked
                WHERE ranked.rn > 1
            ) dups
            WHERE le.id = dups.id
            """
        )
    )
    op.execute(
        sa.text(
            """
            DELETE FROM raw_lastfm_scrobbles r
            USING (
                SELECT id
                FROM (
                    SELECT
                        id,
                        ROW_NUMBER() OVER (
                            PARTITION BY lastfm_username, scrobbled_at, artist_name_raw, track_name_raw
                            ORDER BY id
                        ) AS rn
                    FROM raw_lastfm_scrobbles
                    WHERE scrobbled_at IS NOT NULL
                      AND artist_name_raw IS NOT NULL
                      AND track_name_raw IS NOT NULL
                ) ranked
                WHERE ranked.rn > 1
            ) dups
            WHERE r.id = dups.id
            """
        )
    )

    op.create_index(op.f("ix_listening_events_source_user_id"), "listening_events", ["source_user_id"], unique=False)
    op.create_index(op.f("ix_listening_events_played_at_unix"), "listening_events", ["played_at_unix"], unique=False)
    op.create_unique_constraint(
        "uq_listening_events_user_played_artist_track",
        "listening_events",
        ["source_user_id", "played_at_unix", "artist_name", "track_name"],
    )
    op.create_unique_constraint(
        "uq_raw_lastfm_scrobbles_user_time_artist_track",
        "raw_lastfm_scrobbles",
        ["lastfm_username", "scrobbled_at", "artist_name_raw", "track_name_raw"],
    )

    op.create_table(
        "sync_states",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.String(length=255), nullable=False),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("historical_sync_complete", sa.Boolean(), nullable=False),
        sa.Column("sync_status", sa.String(length=32), nullable=False),
        sa.Column("last_successful_sync_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("latest_synced_scrobble_unix", sa.BigInteger(), nullable=True),
        sa.Column("oldest_synced_scrobble_unix", sa.BigInteger(), nullable=True),
        sa.Column("last_backfill_page_reached", sa.Integer(), nullable=False),
        sa.Column("last_error", sa.String(length=2048), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "source", name="uq_sync_states_user_source"),
    )
    op.create_index(op.f("ix_sync_states_user_id"), "sync_states", ["user_id"], unique=False)
    op.create_index(op.f("ix_sync_states_source"), "sync_states", ["source"], unique=False)


def downgrade() -> None:
    """Revert sync state and smart key additions."""

    op.drop_index(op.f("ix_sync_states_source"), table_name="sync_states")
    op.drop_index(op.f("ix_sync_states_user_id"), table_name="sync_states")
    op.drop_table("sync_states")

    op.drop_constraint(
        "uq_raw_lastfm_scrobbles_user_time_artist_track",
        "raw_lastfm_scrobbles",
        type_="unique",
    )
    op.drop_constraint("uq_listening_events_user_played_artist_track", "listening_events", type_="unique")
    op.drop_index(op.f("ix_listening_events_played_at_unix"), table_name="listening_events")
    op.drop_index(op.f("ix_listening_events_source_user_id"), table_name="listening_events")
    op.drop_column("listening_events", "played_at_unix")
    op.drop_column("listening_events", "source_user_id")

