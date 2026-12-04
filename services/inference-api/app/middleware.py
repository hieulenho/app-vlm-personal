"""Request lifecycle middleware and opt-in API authentication."""
from __future__ import annotations

import hmac
import os
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from services.observability import bind_request


class CorrelationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        correlation, request_id = bind_request(
            correlation_id=request.headers.get("X-Correlation-ID"),
            request_id=request.headers.get("X-Request-ID"),
        )
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation
        response.headers["X-Request-ID"] = request_id
        return response


class ApiKeyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        expected = os.environ.get("VLM_API_KEY")
        mode = os.environ.get("VLM_AUTH_MODE", "off").lower().strip()
        public = request.url.path in {"/", "/api/v1/health", "/api/v1/ready"}
        if mode not in {"", "off", "disabled"} and not public:
            if not expected:
                return JSONResponse({"error_code": "UNAUTHORIZED", "message": "Authentication is not configured"}, status_code=503)
            supplied = request.headers.get("Authorization", "")
            scheme, _, token = supplied.partition(" ")
            if scheme.lower() != "bearer" or not token.strip() or not hmac.compare_digest(token.strip(), expected):
                return JSONResponse({"error_code": "UNAUTHORIZED", "message": "Authentication required"}, status_code=401)
        return await call_next(request)
