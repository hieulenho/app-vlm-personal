"""Optional storage protocols and deterministic in-memory implementations."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Sequence

from .contracts import ObjectObservation, PersistentObject, RetrievalRecord


@dataclass(frozen=True)
class BackendHealth:
    name: str
    available: bool
    reason: str = "ok"


class RelationalMemoryStore(Protocol):
    def put_object(self, record: PersistentObject) -> None: ...
    def get_object(self, persistent_object_id: str) -> PersistentObject | None: ...
    def put_observation(self, record: ObjectObservation) -> None: ...
    def observations(self, session_id: str | None = None) -> Sequence[ObjectObservation]: ...
    def update_object(self, record: PersistentObject) -> None: ...
    def health(self) -> BackendHealth: ...


class VectorMemoryStore(Protocol):
    def upsert(self, persistent_object_id: str, vector: tuple[float, ...], *, verified: bool) -> None: ...
    def delete(self, persistent_object_id: str) -> None: ...
    def search(self, vector: tuple[float, ...], *, top_k: int) -> list[tuple[str, float]]: ...
    def health(self) -> BackendHealth: ...


class EvidenceStore(Protocol):
    def put(self, evidence_id: str, content: bytes, content_type: str) -> str: ...
    def delete(self, evidence_id: str) -> bool: ...
    def health(self) -> BackendHealth: ...


class InMemoryMemoryStore:
    """Small deterministic store used by tests and degraded local mode."""

    def __init__(self) -> None:
        self._objects: dict[str, PersistentObject] = {}
        self._observations: dict[str, ObjectObservation] = {}

    def put_object(self, record: PersistentObject) -> None:
        self._objects[record.persistent_object_id] = record

    def get_object(self, persistent_object_id: str) -> PersistentObject | None:
        return self._objects.get(persistent_object_id)

    def put_observation(self, record: ObjectObservation) -> None:
        self._observations[record.observation_id] = record

    def observations(self, session_id: str | None = None) -> Sequence[ObjectObservation]:
        values = tuple(self._observations.values())
        if session_id is None:
            return values
        return tuple(item for item in values if item.provenance.session_id == session_id)

    def update_object(self, record: PersistentObject) -> None:
        if record.persistent_object_id not in self._objects:
            raise KeyError(record.persistent_object_id)
        self._objects[record.persistent_object_id] = record

    def health(self) -> BackendHealth:
        return BackendHealth("memory", True)


class InMemoryVectorStore:
    def __init__(self) -> None:
        self._vectors: dict[str, tuple[tuple[float, ...], bool]] = {}

    def upsert(self, persistent_object_id: str, vector: tuple[float, ...], *, verified: bool) -> None:
        self._vectors[persistent_object_id] = (tuple(float(x) for x in vector), verified)

    def delete(self, persistent_object_id: str) -> None:
        self._vectors.pop(persistent_object_id, None)

    def search(self, vector: tuple[float, ...], *, top_k: int) -> list[tuple[str, float]]:
        import math

        query = tuple(float(x) for x in vector)
        results: list[tuple[str, float]] = []
        for object_id, (candidate, verified) in self._vectors.items():
            if not verified or len(candidate) != len(query):
                continue
            qnorm = math.sqrt(sum(x * x for x in query))
            cnorm = math.sqrt(sum(x * x for x in candidate))
            if not qnorm or not cnorm:
                continue
            score = (sum(a * b for a, b in zip(query, candidate)) / qnorm / cnorm + 1.0) / 2.0
            results.append((object_id, score))
        return sorted(results, key=lambda item: (-round(item[1], 8), item[0]))[: max(0, top_k)]

    def health(self) -> BackendHealth:
        return BackendHealth("memory-vector", True)


class InMemoryEvidenceStore:
    def __init__(self) -> None:
        self._objects: dict[str, tuple[bytes, str]] = {}

    def put(self, evidence_id: str, content: bytes, content_type: str) -> str:
        self._objects[evidence_id] = (bytes(content), content_type)
        return evidence_id

    def delete(self, evidence_id: str) -> bool:
        return self._objects.pop(evidence_id, None) is not None

    def health(self) -> BackendHealth:
        return BackendHealth("memory-evidence", True)
