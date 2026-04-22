"""add_spotify_oauth_tokens

Revision ID: bd8dce16a730
Revises: c7536154c993
Create Date: 2026-04-21 16:59:56.029631
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'bd8dce16a730'
down_revision: Union[str, None] = 'c7536154c993'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create table for local Spotify OAuth token persistence."""
    op.create_table('spotify_oauth_tokens',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('provider_key', sa.String(length=64), nullable=False),
    sa.Column('access_token', sa.String(length=2048), nullable=False),
    sa.Column('refresh_token', sa.String(length=2048), nullable=True),
    sa.Column('token_type', sa.String(length=32), nullable=False),
    sa.Column('scope', sa.String(length=1024), nullable=True),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('spotify_user_id', sa.String(length=128), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('provider_key')
    )


def downgrade() -> None:
    """Drop local Spotify OAuth token storage table."""
    op.drop_table('spotify_oauth_tokens')
