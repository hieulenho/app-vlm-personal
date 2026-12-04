"""Small JSON-over-HTTP clients for private split inference services."""

from __future__ import annotations

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler
from typing import Any
import os

try:
    from .observability import request_headers
except (ImportError, KeyError):  # AST-extracted compatibility path
    def request_headers():
        return {}


class SplitServiceError(RuntimeError):
    """Raised when a private split service is unavailable or rejects a request."""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

_post_opener = build_opener(_NoRedirect())

def _http_error(url: str, exc: HTTPError) -> SplitServiceError:
    # Bound diagnostics and never replay inference POSTs to redirect targets.
    body = exc.read(2048).decode("utf-8", errors="replace")
    location = (exc.headers.get("Location", "") if exc.headers else "")[:512]
    return SplitServiceError(
        f"Split service request failed at {url}: HTTP {exc.code}; "
        f"Location={location!r}; body={body!r}"
    )

def post_json(url: str, payload: dict[str, Any], timeout: float = 30.0, headers: dict[str, str] | None = None) -> dict[str, Any]:
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    request_headers_value = {"Content-Type": "application/json", "Accept": "application/json", **request_headers(), **(headers or {})}
    token = os.environ.get("VLM_INTERNAL_TOKEN")
    if token:
        request_headers_value["X-Internal-Token"] = token
    request = Request(
        url.rstrip("/") or url,
        data=body,
        headers=request_headers_value,
        method="POST",
    )
    try:
        with _post_opener.open(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise _http_error(url, exc) from exc
    except (URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        raise SplitServiceError(f"Split service request failed at {url}: upstream unavailable") from exc
    if not isinstance(result, dict):
        raise SplitServiceError(f"Split service returned a non-object response: {url}")
    return result


def get_json(url: str, timeout: float = 5.0, headers: dict[str, str] | None = None) -> dict[str, Any]:
    request_headers_value = {"Accept": "application/json", **request_headers(), **(headers or {})}
    token = os.environ.get("VLM_INTERNAL_TOKEN")
    if token:
        request_headers_value["X-Internal-Token"] = token
    request = Request(url, headers=request_headers_value, method="GET")
    try:
        with _post_opener.open(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise _http_error(url, exc) from exc
    except (URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        raise SplitServiceError(f"Split service request failed at {url}: upstream unavailable") from exc
    if not isinstance(result, dict):
        raise SplitServiceError(f"Split service returned a non-object response: {url}")
    return result
