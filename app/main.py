
from fastapi import FastAPI

from app.api.analytics import router as analytics_router
from app.api.auth import router as auth_router
from app.api.health import router as health_router
from app.api.lastfm_sync import router as lastfm_sync_router
from app.api.sync import router as sync_router
from app.core.config import get_settings


def create_app() -> FastAPI:
    """Construct and configure the FastAPI instance.

    Using a small ``create_app`` function (instead of only module-level code) makes tests
    easier because they can build isolated app objects with overridden settings later.
    """

    settings = get_settings()
    application = FastAPI(title=settings.app_name)
    application.include_router(analytics_router)
    application.include_router(auth_router)
    application.include_router(health_router)
    application.include_router(lastfm_sync_router)
    application.include_router(sync_router)
    return application


app = create_app()
