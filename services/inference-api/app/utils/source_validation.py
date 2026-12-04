"""Validation for user-provided capture and stream sources."""

from __future__ import annotations

import ipaddress
import os
from urllib.parse import urlsplit

_ALLOWED_SCHEMES = {"http", "https", "rtsp", "rtsps"}
_BLOCKED_HOSTS = {"localhost", "host.docker.internal", "vlm-yolo", "vlm-tracking", "vlm-qwen"}


def validate_stream_source(source: str) -> str:
    """Reject local files, metadata/link-local targets, and non-allowlisted hosts."""

    value = str(source or "").strip()
    parsed = urlsplit(value)
    if parsed.scheme.lower() not in _ALLOWED_SCHEMES or not parsed.hostname or parsed.username:
        raise ValueError("stream source must be an allowlisted network URL")
    host = parsed.hostname.lower()
    allowlist = {item.strip().lower() for item in os.environ.get("VLM_STREAM_ALLOWED_HOSTS", "").split(",") if item.strip()}
    if host not in allowlist:
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            address = None
        if address is not None and (address.is_loopback or address.is_link_local or address.is_private or str(address) == "169.254.169.254"):
            raise ValueError("stream source host is not allowed")
        if host in _BLOCKED_HOSTS or not allowlist:
            raise ValueError("stream source host is not allowlisted")
    return value


def validate_capture_source(source: str) -> str | int:
    value = str(source or "").strip()
    if value.isdigit() and 0 <= int(value) <= 9:
        return int(value)
    return validate_stream_source(value)
