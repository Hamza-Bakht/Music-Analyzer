"""Application configuration loaded from environment variables.

Why this file exists
--------------------
Web services need settings (database URLs, secrets, feature flags) that change between
machines. Hard-coding them is brittle; reading *environment variables* is the standard
approach because containers and hosting platforms inject configuration that way.

``pydantic-settings`` validates those values when the process starts, so mis-typed URLs
or missing required keys fail fast with a clear error instead of failing deep inside a
request handler.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly typed view of the environment variables this service understands."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = Field(
        default="Media Taste Analyzer",
        validation_alias="APP_NAME",
        description="Shown in responses where a friendly service name is useful.",
    )
    debug: bool = Field(
        default=False,
        validation_alias="DEBUG",
        description="When true, SQLAlchemy echoes SQL statements (verbose, dev-only).",
    )
    database_url: str = Field(
        ...,
        validation_alias="DATABASE_URL",
        description="SQLAlchemy database URL for PostgreSQL (psycopg driver).",
    )
    lastfm_base_url: str = Field(
        default="https://ws.audioscrobbler.com/2.0/",
        validation_alias="LASTFM_BASE_URL",
        description="Base URL for Last.fm API requests.",
    )
    lastfm_api_key: str = Field(
        default="",
        validation_alias="LASTFM_API_KEY",
        description="Last.fm API key used by ingestion endpoints.",
    )
    lastfm_username: str = Field(
        default="",
        validation_alias="LASTFM_USERNAME",
        description="Default Last.fm username for sync endpoints when query param is omitted.",
    )
    lastfm_timeout_seconds: float = Field(
        default=10.0,
        validation_alias="LASTFM_TIMEOUT_SECONDS",
        description="HTTP timeout for Last.fm requests.",
    )
    lastfm_min_request_interval_seconds: float = Field(
        default=0.35,
        validation_alias="LASTFM_MIN_REQUEST_INTERVAL_SECONDS",
        description="Minimum delay between Last.fm API calls to reduce rate-limit pressure.",
    )
    spotify_base_url: str = Field(
        default="https://api.spotify.com/v1",
        validation_alias="SPOTIFY_BASE_URL",
        description="Base URL for Spotify Web API requests.",
    )
    spotify_client_id: str = Field(
        default="",
        validation_alias="SPOTIFY_CLIENT_ID",
        description="Spotify application client ID.",
    )
    spotify_client_secret: str = Field(
        default="",
        validation_alias="SPOTIFY_CLIENT_SECRET",
        description="Spotify application client secret.",
    )
    spotify_redirect_uri: str = Field(
        default="http://localhost:8000/auth/spotify/callback",
        validation_alias="SPOTIFY_REDIRECT_URI",
        description="OAuth redirect URI for Spotify Authorization Code flow.",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached ``Settings`` instance.

    ``lru_cache`` ensures we only parse environment variables once per process, which is
    cheaper and avoids subtle bugs if code accidentally mutates the returned object.
    """

    return Settings()
