"""Operational endpoints used by load balancers, humans, and deployment systems.

Why this file exists
--------------------
A *health check* answers: "Is this process alive and behaving sanely?" Platforms like
Kubernetes distinguish *liveness* (restart if unhealthy) from *readiness* (stop sending
traffic). This scaffold exposes a simple liveness-style endpoint that does not touch the
database, so temporary database outages do not make the whole API look "dead".

If you later want a deeper check (for example ``SELECT 1``), add a separate route such
as ``/ready`` so orchestrators can configure probes differently.
"""

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.core.config import get_settings

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Structured JSON returned by ``GET /health``."""

    status: str = Field(description="Overall health label.")
    service: str = Field(description="Human-readable application name.")


@router.get("/health", response_model=HealthResponse)
def read_health() -> HealthResponse:
    """Return a minimal health payload.

    Keeping this endpoint cheap and dependency-free avoids false negatives when Postgres
    is momentarily unavailable but the API process itself is fine.
    """

    settings = get_settings()
    return HealthResponse(status="healthy", service=settings.app_name)
