"""Opt-in memory runtime; construction never touches external services by default."""
from __future__ import annotations

from football_tracking.memory import (
    InMemoryMemoryStore,
    InMemoryVectorStore,
    MemoryPolicy,
    RAGContextBuilder,
    VerifiedOnlyRetriever,
)
from football_tracking.memory.async_writer import AsyncMemoryWriteQueue
from football_tracking.memory.service import ObjectMemoryService


class MemoryRuntime:
    def __init__(self, policy: MemoryPolicy | None = None) -> None:
        self.policy = policy or MemoryPolicy.from_env()
        self.relational = InMemoryMemoryStore()
        self.vectors = InMemoryVectorStore()
        self.service = ObjectMemoryService(self.relational, self.vectors)
        self.retriever = VerifiedOnlyRetriever(self.relational, self.vectors)
        self.context_builder = RAGContextBuilder()
        self.writer = AsyncMemoryWriteQueue(self._write, maxsize=self.policy.max_queue_size, max_retries=self.policy.max_retries, backoff=self.policy.retry_backoff_seconds)

    def _write(self, operation: object) -> None:
        if callable(operation):
            operation()

    def enqueue_candidate(self, operation: object, key: str):
        return self.writer.enqueue(operation, idempotency_key=key, verification_status="unverified")

    def diagnostics(self) -> dict[str, object]:
        return {
            "enabled": self.policy.enabled,
            "relational": self.relational.health().__dict__,
            "vector": self.vectors.health().__dict__,
            "dropped_queue_full_count": self.writer.dropped_queue_full_count,
            "failed_write_count": self.writer.failed_write_count,
            "dead_letter_count": self.writer.dead_letter_count,
        }

    def close(self) -> None:
        self.writer.close()
