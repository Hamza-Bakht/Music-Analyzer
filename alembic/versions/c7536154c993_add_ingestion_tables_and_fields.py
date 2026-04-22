"""add_ingestion_tables_and_fields

Revision ID: c7536154c993
Revises: 6f13f6e6ca8c
Create Date: 2026-04-20 11:42:29.927020
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'c7536154c993'
down_revision: Union[str, None] = '6f13f6e6ca8c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create ingestion tables and evolve Last.fm/listening schema without data loss."""
    op.create_table('canonical_artists',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('source', sa.String(length=50), nullable=False),
    sa.Column('source_artist_id', sa.String(length=128), nullable=False),
    sa.Column('name', sa.String(length=512), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('source', 'source_artist_id', name='uq_canonical_artists_source_source_artist_id')
    )
    op.create_index(op.f('ix_canonical_artists_source'), 'canonical_artists', ['source'], unique=False)
    op.create_table('raw_spotify_artists',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('spotify_user_id', sa.String(length=128), nullable=True),
    sa.Column('spotify_artist_id', sa.String(length=128), nullable=False),
    sa.Column('source_endpoint', sa.String(length=64), nullable=False),
    sa.Column('ingested_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('payload_json', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('spotify_user_id', 'spotify_artist_id', 'source_endpoint', name='uq_raw_spotify_artists_user_artist_endpoint')
    )
    op.create_index(op.f('ix_raw_spotify_artists_spotify_artist_id'), 'raw_spotify_artists', ['spotify_artist_id'], unique=False)
    op.create_index(op.f('ix_raw_spotify_artists_spotify_user_id'), 'raw_spotify_artists', ['spotify_user_id'], unique=False)
    op.create_table('raw_spotify_recently_played',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('spotify_user_id', sa.String(length=128), nullable=True),
    sa.Column('spotify_track_id', sa.String(length=128), nullable=False),
    sa.Column('played_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ingested_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('payload_json', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('spotify_user_id', 'spotify_track_id', 'played_at', name='uq_raw_spotify_recently_played_user_track_played_at')
    )
    op.create_index(op.f('ix_raw_spotify_recently_played_played_at'), 'raw_spotify_recently_played', ['played_at'], unique=False)
    op.create_index(op.f('ix_raw_spotify_recently_played_spotify_track_id'), 'raw_spotify_recently_played', ['spotify_track_id'], unique=False)
    op.create_index(op.f('ix_raw_spotify_recently_played_spotify_user_id'), 'raw_spotify_recently_played', ['spotify_user_id'], unique=False)
    op.create_table('raw_spotify_saved_tracks',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('spotify_user_id', sa.String(length=128), nullable=True),
    sa.Column('spotify_track_id', sa.String(length=128), nullable=False),
    sa.Column('saved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ingested_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('payload_json', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('spotify_user_id', 'spotify_track_id', 'saved_at', name='uq_raw_spotify_saved_tracks_user_track_saved_at')
    )
    op.create_index(op.f('ix_raw_spotify_saved_tracks_saved_at'), 'raw_spotify_saved_tracks', ['saved_at'], unique=False)
    op.create_index(op.f('ix_raw_spotify_saved_tracks_spotify_track_id'), 'raw_spotify_saved_tracks', ['spotify_track_id'], unique=False)
    op.create_index(op.f('ix_raw_spotify_saved_tracks_spotify_user_id'), 'raw_spotify_saved_tracks', ['spotify_user_id'], unique=False)
    op.create_table('raw_spotify_tracks',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('spotify_user_id', sa.String(length=128), nullable=True),
    sa.Column('spotify_track_id', sa.String(length=128), nullable=False),
    sa.Column('source_endpoint', sa.String(length=64), nullable=False),
    sa.Column('ingested_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('payload_json', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('spotify_user_id', 'spotify_track_id', 'source_endpoint', name='uq_raw_spotify_tracks_user_track_endpoint')
    )
    op.create_index(op.f('ix_raw_spotify_tracks_spotify_track_id'), 'raw_spotify_tracks', ['spotify_track_id'], unique=False)
    op.create_index(op.f('ix_raw_spotify_tracks_spotify_user_id'), 'raw_spotify_tracks', ['spotify_user_id'], unique=False)
    op.create_table('canonical_tracks',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('source', sa.String(length=50), nullable=False),
    sa.Column('source_track_id', sa.String(length=128), nullable=False),
    sa.Column('name', sa.String(length=512), nullable=False),
    sa.Column('canonical_artist_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['canonical_artist_id'], ['canonical_artists.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('source', 'source_track_id', name='uq_canonical_tracks_source_source_track_id')
    )
    op.create_index(op.f('ix_canonical_tracks_source'), 'canonical_tracks', ['source'], unique=False)
    # Add source with a temporary server default so existing rows can be backfilled safely.
    op.add_column(
        'listening_events',
        sa.Column('source', sa.String(length=50), nullable=False, server_default='lastfm'),
    )
    op.add_column('listening_events', sa.Column('raw_artist_name', sa.String(length=512), nullable=True))
    op.add_column('listening_events', sa.Column('raw_track_name', sa.String(length=512), nullable=True))
    op.add_column('listening_events', sa.Column('raw_album_name', sa.String(length=512), nullable=True))
    op.create_index(op.f('ix_listening_events_source'), 'listening_events', ['source'], unique=False)
    op.create_unique_constraint('uq_listening_events_source_raw_names_occurred_at', 'listening_events', ['source', 'raw_artist_name', 'raw_track_name', 'occurred_at'])
    op.alter_column('listening_events', 'source', server_default=None)
    op.add_column('raw_lastfm_scrobbles', sa.Column('artist_name_raw', sa.String(length=512), nullable=True))
    op.add_column('raw_lastfm_scrobbles', sa.Column('track_name_raw', sa.String(length=512), nullable=True))
    op.add_column('raw_lastfm_scrobbles', sa.Column('album_name_raw', sa.String(length=512), nullable=True))
    op.add_column('raw_lastfm_scrobbles', sa.Column('lastfm_track_mbid', sa.String(length=64), nullable=True))
    op.add_column('raw_lastfm_scrobbles', sa.Column('lastfm_artist_mbid', sa.String(length=64), nullable=True))
    # Rename previous columns so existing data remains intact.
    op.alter_column('raw_lastfm_scrobbles', 'listened_at_utc', new_column_name='scrobbled_at')
    op.alter_column('raw_lastfm_scrobbles', 'payload', new_column_name='payload_json')
    op.drop_index(op.f('ix_raw_lastfm_scrobbles_listened_at_utc'), table_name='raw_lastfm_scrobbles')
    op.create_index(op.f('ix_raw_lastfm_scrobbles_lastfm_artist_mbid'), 'raw_lastfm_scrobbles', ['lastfm_artist_mbid'], unique=False)
    op.create_index(op.f('ix_raw_lastfm_scrobbles_lastfm_track_mbid'), 'raw_lastfm_scrobbles', ['lastfm_track_mbid'], unique=False)
    op.create_index(op.f('ix_raw_lastfm_scrobbles_scrobbled_at'), 'raw_lastfm_scrobbles', ['scrobbled_at'], unique=False)


def downgrade() -> None:
    """Revert ingestion tables and restore previous Last.fm/listening columns."""
    op.drop_index(op.f('ix_raw_lastfm_scrobbles_scrobbled_at'), table_name='raw_lastfm_scrobbles')
    op.drop_index(op.f('ix_raw_lastfm_scrobbles_lastfm_track_mbid'), table_name='raw_lastfm_scrobbles')
    op.drop_index(op.f('ix_raw_lastfm_scrobbles_lastfm_artist_mbid'), table_name='raw_lastfm_scrobbles')
    op.create_index(op.f('ix_raw_lastfm_scrobbles_listened_at_utc'), 'raw_lastfm_scrobbles', ['scrobbled_at'], unique=False)
    op.alter_column('raw_lastfm_scrobbles', 'payload_json', new_column_name='payload')
    op.alter_column('raw_lastfm_scrobbles', 'scrobbled_at', new_column_name='listened_at_utc')
    op.drop_column('raw_lastfm_scrobbles', 'lastfm_artist_mbid')
    op.drop_column('raw_lastfm_scrobbles', 'lastfm_track_mbid')
    op.drop_column('raw_lastfm_scrobbles', 'album_name_raw')
    op.drop_column('raw_lastfm_scrobbles', 'track_name_raw')
    op.drop_column('raw_lastfm_scrobbles', 'artist_name_raw')
    op.drop_constraint('uq_listening_events_source_raw_names_occurred_at', 'listening_events', type_='unique')
    op.drop_index(op.f('ix_listening_events_source'), table_name='listening_events')
    op.drop_column('listening_events', 'raw_album_name')
    op.drop_column('listening_events', 'raw_track_name')
    op.drop_column('listening_events', 'raw_artist_name')
    op.drop_column('listening_events', 'source')
    op.drop_index(op.f('ix_canonical_tracks_source'), table_name='canonical_tracks')
    op.drop_table('canonical_tracks')
    op.drop_index(op.f('ix_raw_spotify_tracks_spotify_user_id'), table_name='raw_spotify_tracks')
    op.drop_index(op.f('ix_raw_spotify_tracks_spotify_track_id'), table_name='raw_spotify_tracks')
    op.drop_table('raw_spotify_tracks')
    op.drop_index(op.f('ix_raw_spotify_saved_tracks_spotify_user_id'), table_name='raw_spotify_saved_tracks')
    op.drop_index(op.f('ix_raw_spotify_saved_tracks_spotify_track_id'), table_name='raw_spotify_saved_tracks')
    op.drop_index(op.f('ix_raw_spotify_saved_tracks_saved_at'), table_name='raw_spotify_saved_tracks')
    op.drop_table('raw_spotify_saved_tracks')
    op.drop_index(op.f('ix_raw_spotify_recently_played_spotify_user_id'), table_name='raw_spotify_recently_played')
    op.drop_index(op.f('ix_raw_spotify_recently_played_spotify_track_id'), table_name='raw_spotify_recently_played')
    op.drop_index(op.f('ix_raw_spotify_recently_played_played_at'), table_name='raw_spotify_recently_played')
    op.drop_table('raw_spotify_recently_played')
    op.drop_index(op.f('ix_raw_spotify_artists_spotify_user_id'), table_name='raw_spotify_artists')
    op.drop_index(op.f('ix_raw_spotify_artists_spotify_artist_id'), table_name='raw_spotify_artists')
    op.drop_table('raw_spotify_artists')
    op.drop_index(op.f('ix_canonical_artists_source'), table_name='canonical_artists')
    op.drop_table('canonical_artists')
