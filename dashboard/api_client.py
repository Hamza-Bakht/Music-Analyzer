"""Small API client wrapper for dashboard-to-backend communication."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx


@dataclass
class ApiResult:
    """Simple standardized API result object."""

    ok: bool
    data: Any | None = None
    error: str | None = None


class MediaTasteApiClient:
    """Typed wrapper for Media Taste Analyzer FastAPI endpoints."""

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    def get_overview(self, *, start_date: str | None = None, end_date: str | None = None) -> ApiResult:
        return self._get("/analytics/overview", params=self._date_params(start_date=start_date, end_date=end_date))

    def get_top_artists(
        self,
        *,
        limit: int = 10,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> ApiResult:
        params = {"limit": limit, **self._date_params(start_date=start_date, end_date=end_date)}
        return self._get("/analytics/top-artists", params=params)

    def get_top_tracks(
        self,
        *,
        limit: int = 10,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> ApiResult:
        params = {"limit": limit, **self._date_params(start_date=start_date, end_date=end_date)}
        return self._get("/analytics/top-tracks", params=params)

    def get_monthly_listens(self, *, start_date: str | None = None, end_date: str | None = None) -> ApiResult:
        return self._get(
            "/analytics/monthly-listens",
            params=self._date_params(start_date=start_date, end_date=end_date),
        )

    def get_listener_profile(self, *, start_date: str | None = None, end_date: str | None = None) -> ApiResult:
        return self._get(
            "/analytics/listener-profile",
            params=self._date_params(start_date=start_date, end_date=end_date),
        )

    def get_recent_lastfm_events(self, *, limit: int = 20) -> ApiResult:
        return self._get("/sync/lastfm/debug/events", params={"limit": limit})

    def run_lastfm_sync(self, *, user: str | None = None) -> ApiResult:
        params: dict[str, Any] = {}
        if user:
            params["user"] = user
        return self._post("/api/lastfm/sync", params=params)

    def _get(self, path: str, params: dict[str, Any] | None = None) -> ApiResult:
        return self._request("GET", path, params=params)

    def _post(self, path: str, params: dict[str, Any] | None = None) -> ApiResult:
        return self._request("POST", path, params=params)

    def _request(self, method: str, path: str, params: dict[str, Any] | None = None) -> ApiResult:
        url = f"{self.base_url}{path}"
        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.request(method=method, url=url, params=params)
                response.raise_for_status()
                return ApiResult(ok=True, data=response.json())
        except httpx.HTTPStatusError as exc:
            try:
                payload = exc.response.json()
                detail = payload.get("detail")
                if detail:
                    return ApiResult(ok=False, error=f"HTTP {exc.response.status_code}: {detail}")
            except Exception:  # noqa: BLE001
                pass
            return ApiResult(ok=False, error=f"HTTP {exc.response.status_code}: {exc.response.text}")
        except httpx.RequestError as exc:
            return ApiResult(ok=False, error=f"Could not reach backend at {self.base_url}. Error: {exc}")
        except ValueError as exc:
            return ApiResult(ok=False, error=f"Invalid JSON response from backend: {exc}")

    @staticmethod
    def _date_params(*, start_date: str | None, end_date: str | None) -> dict[str, Any]:
        params: dict[str, Any] = {}
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date
        return params

