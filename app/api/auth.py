"""Authentication routes.

These endpoints implement a local Spotify Authorization Code flow:
- `/auth/spotify/login` redirects user to Spotify consent page.
- `/auth/spotify/callback` exchanges code and stores tokens for local ingestion.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.spotify_oauth_service import OAuthCallbackSummary, SpotifyOAuthService

router = APIRouter(prefix="/auth", tags=["auth"])


class SpotifyCallbackResponse(BaseModel):
    message: str
    spotify_user_id: str | None
    has_refresh_token: bool
    expires_at: datetime | None
    scope: str | None


@router.get("/spotify/login")
def spotify_login(db: Session = Depends(get_db)) -> RedirectResponse:
    """Redirect browser to Spotify consent screen."""

    service = SpotifyOAuthService(db)
    login_url = service.build_login_url()
    return RedirectResponse(url=login_url, status_code=302)


@router.get("/spotify/callback", response_model=SpotifyCallbackResponse)
def spotify_callback(
    code: str = Query(..., min_length=1),
    state: str = Query(..., min_length=1),
    error: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> SpotifyCallbackResponse:
    """Handle Spotify redirect: validate state, exchange code, persist local tokens."""

    if error:
        raise HTTPException(status_code=400, detail=f"Spotify OAuth error: {error}")

    try:
        service = SpotifyOAuthService(db)
        result: OAuthCallbackSummary = service.handle_callback(code=code, state=state)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Spotify callback failed: {exc}") from exc

    return SpotifyCallbackResponse(
        message="Spotify OAuth completed. Tokens stored for local sync runs.",
        spotify_user_id=result.spotify_user_id,
        has_refresh_token=result.has_refresh_token,
        expires_at=result.expires_at,
        scope=result.scope,
    )
