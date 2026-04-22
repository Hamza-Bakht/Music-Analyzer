"""add_enrichment_fields_and_lastfm_tags

Revision ID: 9f4b7f5fd201
Revises: bd8dce16a730
Create Date: 2026-04-22 11:40:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "9f4b7f5fd201"
down_revision: Union[str, None] = "bd8dce16a730"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add richer canonical metadata and Last.fm tag enrichment tables."""

    op.add_column("canonical_artists", sa.Column("genres_csv", sa.String(length=2048), nullable=True))
    op.add_column("canonical_artists", sa.Column("popularity", sa.Integer(), nullable=True))

    op.add_column("canonical_tracks", sa.Column("album_name", sa.String(length=512), nullable=True))
    op.add_column("canonical_tracks", sa.Column("duration_ms", sa.Integer(), nullable=True))
    op.add_column("canonical_tracks", sa.Column("popularity", sa.Integer(), nullable=True))
    op.add_column("canonical_tracks", sa.Column("explicit", sa.Boolean(), nullable=True))

    op.create_table(
        "lastfm_album_tags",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("album_name", sa.String(length=512), nullable=False),
        sa.Column("artist_name", sa.String(length=512), nullable=False),
        sa.Column("tag_name", sa.String(length=255), nullable=False),
        sa.Column("tag_count", sa.Integer(), nullable=True),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("album_name", "artist_name", "tag_name", name="uq_lastfm_album_tags_identity_tag"),
    )
    op.create_index(op.f("ix_lastfm_album_tags_tag_name"), "lastfm_album_tags", ["tag_name"], unique=False)

    op.create_table(
        "lastfm_track_tags",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("lastfm_track_mbid", sa.String(length=64), nullable=True),
        sa.Column("track_name", sa.String(length=512), nullable=False),
        sa.Column("artist_name", sa.String(length=512), nullable=False),
        sa.Column("tag_name", sa.String(length=255), nullable=False),
        sa.Column("tag_count", sa.Integer(), nullable=True),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "lastfm_track_mbid",
            "track_name",
            "artist_name",
            "tag_name",
            name="uq_lastfm_track_tags_identity_tag",
        ),
    )
    op.create_index(op.f("ix_lastfm_track_tags_lastfm_track_mbid"), "lastfm_track_tags", ["lastfm_track_mbid"], unique=False)
    op.create_index(op.f("ix_lastfm_track_tags_tag_name"), "lastfm_track_tags", ["tag_name"], unique=False)


def downgrade() -> None:
    """Remove enrichment tables and canonical metadata fields."""

    op.drop_index(op.f("ix_lastfm_track_tags_tag_name"), table_name="lastfm_track_tags")
    op.drop_index(op.f("ix_lastfm_track_tags_lastfm_track_mbid"), table_name="lastfm_track_tags")
    op.drop_table("lastfm_track_tags")

    op.drop_index(op.f("ix_lastfm_album_tags_tag_name"), table_name="lastfm_album_tags")
    op.drop_table("lastfm_album_tags")

    op.drop_column("canonical_tracks", "explicit")
    op.drop_column("canonical_tracks", "popularity")
    op.drop_column("canonical_tracks", "duration_ms")
    op.drop_column("canonical_tracks", "album_name")

    op.drop_column("canonical_artists", "popularity")
    op.drop_column("canonical_artists", "genres_csv")
