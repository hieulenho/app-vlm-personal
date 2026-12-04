"""Fail-closed authentication for private split-service boundaries."""

from __future__ import annotations

import hmac
import os

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse


class InternalAuthMiddleware(BaseHTTPMiddleware):
    """Require the configured internal token on non-probe worker routes."""

    async def dispatch(self, request: Request, call_next):
        if request.url.path in {"/", "/health", "/ready"}:
            return await call_next(request)
        mode = os.environ.get("VLM_INTERNAL_AUTH_MODE", "off").lower().strip()
        expected = os.environ.get("VLM_INTERNAL_TOKEN")
        if mode in {"", "off", "disabled"} and not expected:
            return await call_next(request)
        if not expected:
            return JSONResponse(
                {"error_code": "INTERNAL_AUTH_UNAVAILABLE", "message": "Internal authentication is not configured"},
                status_code=503,
            )
        supplied = request.headers.get("X-Internal-Token", "")
        if not supplied or not hmac.compare_digest(supplied, expected):
            return JSONResponse(
                {"error_code": "INTERNAL_UNAUTHORIZED", "message": "Internal authentication required"},
                status_code=401,
            )
        return await call_next(request)
