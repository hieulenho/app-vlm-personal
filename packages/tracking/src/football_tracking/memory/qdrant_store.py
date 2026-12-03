"""Optional Qdrant boundary; no client dependency is required for CI."""
from __future__ import annotations

from urllib.parse import urlparse

from .storage import BackendHealth, InMemoryVectorStore


class QdrantConfigurationError(ValueError):
    pass


class QdrantVectorStore(InMemoryVectorStore):
    """Contract-compatible fallback adapter until a configured transport is supplied.

    The local implementation deliberately does not silently connect to an unauthenticated
    remote service. A production transport can subclass this boundary and implement the
    same verified-only operations.
    """

    def __init__(self, endpoint: str, *, api_key: str | None = None, require_tls: bool = True) -> None:
        parsed = urlparse(endpoint)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise QdrantConfigurationError("Qdrant endpoint must be an absolute HTTP URL")
        host = (parsed.hostname or "").lower()
        loopback = host in {"localhost", "127.0.0.1", "::1"}
        if not loopback and not api_key:
            raise QdrantConfigurationError("remote Qdrant requires an API key")
        if require_tls and not loopback and parsed.scheme != "https":
            raise QdrantConfigurationError("remote Qdrant requires TLS")
        super().__init__()
        self.endpoint = endpoint.rstrip("/")
        self.collection_schema = "vector_memory.v1"
        self._health = BackendHealth("qdrant", False, "transport_not_configured")

    def health(self) -> BackendHealth:
        return self._health
