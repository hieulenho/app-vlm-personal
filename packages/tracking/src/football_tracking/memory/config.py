"""Safe, opt-in memory and bounded RAG policies."""
from __future__ import annotations

from dataclasses import dataclass
import os


@dataclass(frozen=True)
class MemoryPolicy:
    enabled: bool = False
    max_queue_size: int = 64
    max_retries: int = 2
    retry_backoff_seconds: float = 0.05
    max_evidence_bytes: int = 2_000_000
    candidate_ttl_days: int = 7
    deleted_grace_days: int = 7
    require_operator_auth: bool = True
    allow_public_bucket: bool = False

    def __post_init__(self) -> None:
        if self.max_queue_size < 1 or self.max_retries < 0:
            raise ValueError("memory queue limits are invalid")
        if self.max_evidence_bytes < 1 or self.candidate_ttl_days < 1:
            raise ValueError("memory retention limits are invalid")
        if self.allow_public_bucket:
            raise ValueError("public evidence buckets are not allowed")

    @classmethod
    def from_env(cls, environ: dict[str, str] | None = None) -> "MemoryPolicy":
        env = os.environ if environ is None else environ
        return cls(
            enabled=env.get("MEMORY_ENABLED", "false").lower() in {"1", "true", "yes"},
            max_queue_size=int(env.get("MEMORY_MAX_QUEUE", "64")),
            max_retries=int(env.get("MEMORY_MAX_RETRIES", "2")),
            max_evidence_bytes=int(env.get("MEMORY_MAX_EVIDENCE_BYTES", "2000000")),
        )


@dataclass(frozen=True)
class RAGPolicy:
    max_items: int = 5
    max_chars: int = 2048
    max_attributes: int = 8
    max_value_chars: int = 96
    min_similarity_score: float = 0.0

    def __post_init__(self) -> None:
        if self.max_items < 0 or self.max_chars < 0 or self.max_attributes < 0:
            raise ValueError("RAG bounds must be non-negative")
        if not 0.0 <= self.min_similarity_score <= 1.0:
            raise ValueError("min_similarity_score must be in [0,1]")
