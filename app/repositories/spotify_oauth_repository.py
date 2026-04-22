"""Repository for reading/writing Spotify OAuth token rows."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.spotify_oauth_token import SpotifyOAuthToken

LOCAL_PROVIDER_KEY = "spotify_local"


class SpotifyOAuthRepository:
    """Simple persistence layer for local single-user Spotify OAuth state."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_token_row(self) -> SpotifyOAuthToken | None:
        statement = select(SpotifyOAuthToken).where(SpotifyOAuthToken.provider_key == LOCAL_PROVIDER_KEY)
        return self.db.scalar(statement)

    def upsert_token_row(
        self,
        *,
        access_token: str,
        refresh_token: str | None,
        token_type: str,
        scope: str | None,
        expires_at: datetime | None,
        spotify_user_id: str | None,
    ) -> SpotifyOAuthToken:
        row = self.get_token_row()
        if row is None:
            row = SpotifyOAuthToken(
                provider_key=LOCAL_PROVIDER_KEY,
                access_token=access_token,
                refresh_token=refresh_token,
                token_type=token_type,
                scope=scope,
                expires_at=expires_at,
                spotify_user_id=spotify_user_id,
            )
            self.db.add(row)
            self.db.flush()
            return row

        row.access_token = access_token
        if refresh_token:
            row.refresh_token = refresh_token
        row.token_type = token_type
        row.scope = scope
        row.expires_at = expires_at
        row.spotify_user_id = spotify_user_id
        self.db.flush()
        return row
