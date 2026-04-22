"""HTTP client for Spotify Web API endpoints.

This client is deliberately explicit: request methods are small and return raw JSON so
the service layer controls orchestration and persistence.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

import httpx

from app.core.config import get_settings


class SpotifyClient:
    """Small wrapper around selected Spotify API endpoints."""

    def __init__(self, access_token: str) -> None:
        settings = get_settings()
        self._base_url = settings.spotify_base_url.rstrip("/")
        self._access_token = access_token
        self._headers = {"Authorization": f"Bearer {access_token}"}

    def get_current_user_profile(self) -> dict[str, Any]:
        """Return the current Spotify user profile payload."""
        return self._get("/me")

    def get_top_tracks(self, limit: int = 20, time_range: str = "medium_term") -> dict[str, Any]:
        """Return top tracks from `GET /me/top/tracks`."""
        return self._get("/me/top/tracks", params={"limit": limit, "time_range": time_range})

    def get_top_artists(self, limit: int = 20, time_range: str = "medium_term") -> dict[str, Any]:
        """Return top artists from `GET /me/top/artists`."""
        return self._get("/me/top/artists", params={"limit": limit, "time_range": time_range})

    def get_saved_tracks(self, limit: int = 20, offset: int = 0) -> dict[str, Any]:
        """Return saved tracks from `GET /me/tracks`."""
        return self._get("/me/tracks", params={"limit": limit, "offset": offset})

    def get_recently_played(self, limit: int = 20) -> dict[str, Any]:
        """Return recently played tracks from `GET /me/player/recently-played`."""
        return self._get("/me/player/recently-played", params={"limit": limit})

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        response = httpx.get(
            f"{self._base_url}{path}",
            headers=self._headers,
            params=params,
            timeout=15.0,
        )
        response.raise_for_status()
        return response.json()


def exchange_code_for_tokens(code: str) -> dict[str, Any]:
    """Exchange Spotify authorization code for access/refresh tokens."""

    settings = get_settings()
    if not settings.spotify_client_id or not settings.spotify_client_secret:
        raise ValueError("SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET are required.")

    response = httpx.post(
        "https://accounts.spotify.com/api/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": settings.spotify_redirect_uri,
        },
        auth=(settings.spotify_client_id, settings.spotify_client_secret),
        timeout=15.0,
    )
    response.raise_for_status()
    return response.json()


def refresh_access_token(refresh_token: str) -> dict[str, Any]:
    """Refresh Spotify access token using the refresh token."""

    settings = get_settings()
    if not settings.spotify_client_id or not settings.spotify_client_secret:
        raise ValueError("SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET are required.")

    response = httpx.post(
        "https://accounts.spotify.com/api/token",
        data={
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        },
        auth=(settings.spotify_client_id, settings.spotify_client_secret),
        timeout=15.0,
    )
    response.raise_for_status()
    return response.json()


def build_spotify_authorize_url(state: str, scopes: list[str]) -> str:
    """Build the Spotify Authorization Code consent URL.

    This helper is used by future auth routes. It is kept here so auth behavior and
    endpoint shape stay close to the client implementation.
    """

    settings = get_settings()
    if not settings.spotify_client_id:
        raise ValueError("SPOTIFY_CLIENT_ID is required.")
    if not settings.spotify_redirect_uri:
        raise ValueError("SPOTIFY_REDIRECT_URI is required.")
    query = urlencode(
        {
            "client_id": settings.spotify_client_id,
            "response_type": "code",
            "redirect_uri": settings.spotify_redirect_uri,
            "scope": " ".join(scopes),
            "state": state,
        }
    )
    return f"https://accounts.spotify.com/authorize?{query}"
