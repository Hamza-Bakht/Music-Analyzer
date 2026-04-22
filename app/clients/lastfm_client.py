"""HTTP client for Last.fm API endpoints used by ingestion."""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import get_settings


class LastfmClient:
    """Small explicit wrapper for Last.fm API calls."""

    def __init__(self) -> None:
        settings = get_settings()
        self._base_url = settings.lastfm_base_url
        self._api_key = settings.lastfm_api_key
        self._timeout = settings.lastfm_timeout_seconds

    def get_recent_tracks(
        self,
        user: str,
        limit: int = 50,
        page: int = 1,
        from_unix: int | None = None,
    ) -> dict[str, Any]:
        """Fetch recent tracks for a Last.fm username.

        The response is returned as a plain dictionary so services can handle mapping and
        validation explicitly instead of hiding behavior inside the client.
        """

        if not self._api_key:
            raise ValueError("LASTFM_API_KEY is required before calling Last.fm endpoints.")

        params = {
            "method": "user.getrecenttracks",
            "user": user,
            "api_key": self._api_key,
            "format": "json",
            "limit": limit,
            "page": page,
        }
        if from_unix is not None:
            params["from"] = from_unix

        response = httpx.get(self._base_url, params=params, timeout=self._timeout)
        response.raise_for_status()
        payload = response.json()

        if "recenttracks" not in payload:
            raise ValueError("Unexpected Last.fm response shape: missing 'recenttracks'.")

        return payload

    def get_track_top_tags(
        self,
        *,
        track: str,
        artist: str,
        mbid: str | None = None,
    ) -> dict[str, Any]:
        """Fetch `track.getTopTags` payload for a track identity."""

        if not self._api_key:
            raise ValueError("LASTFM_API_KEY is required before calling Last.fm endpoints.")

        params: dict[str, Any] = {
            "method": "track.getTopTags",
            "api_key": self._api_key,
            "format": "json",
        }
        if mbid:
            params["mbid"] = mbid
        else:
            params["track"] = track
            params["artist"] = artist

        response = httpx.get(self._base_url, params=params, timeout=self._timeout)
        response.raise_for_status()
        return response.json()

    def get_album_top_tags(self, *, album: str, artist: str) -> dict[str, Any]:
        """Fetch `album.getTopTags` payload for an album identity."""

        if not self._api_key:
            raise ValueError("LASTFM_API_KEY is required before calling Last.fm endpoints.")

        params = {
            "method": "album.getTopTags",
            "album": album,
            "artist": artist,
            "api_key": self._api_key,
            "format": "json",
        }

        response = httpx.get(self._base_url, params=params, timeout=self._timeout)
        response.raise_for_status()
        return response.json()
