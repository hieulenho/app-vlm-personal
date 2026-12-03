"""Correlation-aware redacted observability helpers for inference services."""
from __future__ import annotations

from contextvars import ContextVar
import json
import logging
import re
import uuid
from typing import Any

from football_tracking.api_contracts import sanitize_id

correlation_id_var: ContextVar[str] = ContextVar("correlation_id", default="")
request_id_var: ContextVar[str] = ContextVar("request_id", default="")

_SENSITIVE = re.compile(r"image|frame|base64|prompt|token|secret|password|authorization|cookie|api[_-]?key", re.I)


def bind_request(*, correlation_id: str | None = None, request_id: str | None = None) -> tuple[str, str]:
    correlation = sanitize_id(correlation_id, prefix="corr")
    request = sanitize_id(request_id, prefix="req")
    correlation_id_var.set(correlation)
    request_id_var.set(request)
    return correlation, request


def request_headers() -> dict[str, str]:
    correlation = correlation_id_var.get() or bind_request()[0]
    request = request_id_var.get() or bind_request()[1]
    return {"X-Correlation-ID": correlation, "X-Request-ID": request}


def redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: "[REDACTED]" if _SENSITIVE.search(str(key)) else redact(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(item) for item in value]
    if isinstance(value, str) and len(value) > 2048:
        return value[:2048] + "…"
    return value


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "correlation_id": correlation_id_var.get() or None,
            "request_id": request_id_var.get() or None,
        }
        extra = getattr(record, "structured", None)
        if isinstance(extra, dict):
            payload["fields"] = redact(extra)
        return json.dumps(payload, ensure_ascii=False, sort_keys=True)


def safe_error(error_code: str, *, correlation_id: str | None = None, request_id: str | None = None) -> dict[str, str]:
    correlation, request = bind_request(correlation_id=correlation_id, request_id=request_id)
    return {"error_code": error_code, "message": "Request could not be completed", "correlation_id": correlation, "request_id": request}
