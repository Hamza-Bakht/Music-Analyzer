"""Business logic for Spotify Authorization Code flow.

This service keeps route handlers thin by owning:
- login URL creation,
- callback code exchange,
- local token persistence,
- token refresh when access token expires.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.clients.spotify_client import (
    SpotifyClient,
    build_spotify_authorize_url,
    exchange_code_for_tokens,
    refresh_access_token,
)
from app.repositories.spotify_oauth_repository import SpotifyOAuthRepository

SPOTIFY_SCOPES = [
    "user-top-read",
    "user-library-read",
    "user-read-recently-played",
]
STATE_TTL_SECONDS = 600

# In local single-user development we keep OAuth state in memory.
# This protects against accidental callback replay/CSRF during a single app run while
# keeping the implementation simple and easy to follow.
_PENDING_STATES: dict[str, datetime] = {}


@dataclass
class OAuthCallbackSummary:
    """Structured result returned after successful callback handling."""

    spotify_user_id: str | None
    has_refresh_token: bool
    expires_at: datetime | None
    scope: str | None


class SpotifyOAuthService:
    """Encapsulates local Spotify OAuth orchestration."""

    def __init__(self, db: Session) -> None:
        self._db = db
        self._repo = SpotifyOAuthRepository(db)

    def build_login_url(self) -> str:
        """Return Spotify consent URL with project scopes.

        OAuth `state` protects callback requests from CSRF/replay attacks.
        For this local single-user phase we store states in an in-memory dictionary with
        a short TTL, which is explicit and beginner-friendly. A production app should
        persist state in secure server-side sessions.
        """

        self._prune_expired_states()
        state = secrets.token_urlsafe(16)
        _PENDING_STATES[state] = datetime.now(tz=timezone.utc) + timedelta(seconds=STATE_TTL_SECONDS)
        return build_spotify_authorize_url(state=state, scopes=SPOTIFY_SCOPES)

    def handle_callback(self, code: str, state: str) -> OAuthCallbackSummary:
        """Validate state, exchange auth code, fetch user profile, and persist tokens."""

        self._consume_state_or_raise(state)

        token_payload = exchange_code_for_tokens(code)
        expires_at = self._compute_expires_at(token_payload.get("expires_in"))

        access_token = token_payload.get("access_token")
        if not access_token:
            raise ValueError("Spotify token response missing access_token.")

        client = SpotifyClient(access_token=access_token)
        profile = client.get_current_user_profile()
        spotify_user_id = profile.get("id")

        row = self._repo.upsert_token_row(
            access_token=access_token,
            refresh_token=token_payload.get("refresh_token"),
            token_type=token_payload.get("token_type", "Bearer"),
            scope=token_payload.get("scope"),
            expires_at=expires_at,
            spotify_user_id=spotify_user_id,
        )
        self._db.commit()

        return OAuthCallbackSummary(
            spotify_user_id=row.spotify_user_id,
            has_refresh_token=bool(row.refresh_token),
            expires_at=row.expires_at,
            scope=row.scope,
        )

    def get_valid_access_token(self) -> str:
        """Return a usable access token, refreshing it when possible."""

        row = self._repo.get_token_row()
        if row is None:
            raise ValueError("No Spotify token stored. Run /auth/spotify/login first.")

        if not self._is_expired(row.expires_at):
            return row.access_token

        if not row.refresh_token:
            raise ValueError("Stored Spotify access token expired and no refresh token is available.")

        refreshed_payload = refresh_access_token(row.refresh_token)
        new_access_token = refreshed_payload.get("access_token")
        if not new_access_token:
            raise ValueError("Spotify refresh response missing access_token.")

        refreshed_expires_at = self._compute_expires_at(refreshed_payload.get("expires_in"))
        self._repo.upsert_token_row(
            access_token=new_access_token,
            refresh_token=refreshed_payload.get("refresh_token") or row.refresh_token,
            token_type=refreshed_payload.get("token_type", row.token_type),
            scope=refreshed_payload.get("scope", row.scope),
            expires_at=refreshed_expires_at,
            spotify_user_id=row.spotify_user_id,
        )
        self._db.commit()
        return new_access_token

    @staticmethod
    def _prune_expired_states() -> None:
        now = datetime.now(tz=timezone.utc)
        for key, expiry in list(_PENDING_STATES.items()):
            if expiry <= now:
                _PENDING_STATES.pop(key, None)

    @staticmethod
    def _consume_state_or_raise(state: str) -> None:
        if not state:
            raise ValueError("Spotify callback missing required state parameter.")

        SpotifyOAuthService._prune_expired_states()
        expiry = _PENDING_STATES.pop(state, None)
        if expiry is None:
            raise ValueError(
                "Spotify callback state is invalid or expired. Start again at /auth/spotify/login."
            )

    @staticmethod
    def _compute_expires_at(expires_in_value: Any) -> datetime | None:
        if expires_in_value is None:
            return None
        try:
            seconds = int(expires_in_value)
        except (TypeError, ValueError):
            return None
        # Safety buffer avoids using a token that expires exactly at request time.
        return datetime.now(tz=timezone.utc) + timedelta(seconds=max(0, seconds - 30))

    @staticmethod
    def _is_expired(expires_at: datetime | None) -> bool:
        if expires_at is None:
            return False
        return datetime.now(tz=timezone.utc) >= expires_at
