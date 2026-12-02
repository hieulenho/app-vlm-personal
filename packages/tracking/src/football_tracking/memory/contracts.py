"""Versioned object-memory, vector-memory, and retrieval contracts."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
import hashlib
import json
import math
from typing import Any

OBJECT_MEMORY_SCHEMA_VERSION = "object_memory.v1"
VECTOR_MEMORY_SCHEMA_VERSION = "vector_memory.v1"
RETRIEVAL_CONTRACT_SCHEMA_VERSION = "retrieval_contract.v1"


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _unit(value: float, name: str) -> float:
    value = float(value)
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be finite and in [0, 1]")
    return value


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    CANDIDATE = "candidate"
    UNKNOWN = "unknown"
    REJECTED = "rejected"
    STALE = "stale"
    ERROR = "error"


class VerificationStatus(str, Enum):
    UNVERIFIED = "unverified"
    HUMAN_REVIEWED = "human_reviewed"
    VERIFIED = "verified"
    INVALIDATED = "invalidated"


class LinkStatus(str, Enum):
    PROPOSED = "proposed"
    VERIFIED = "verified"
    REJECTED = "rejected"
    UNLINKED = "unlinked"


@dataclass(frozen=True)
class Provenance:
    session_id: str
    canonical_track_id: str
    raw_track_id: int | None = None
    frame_id: int | None = None
    provider: str = "unknown"
    model_id: str = "unknown"
    model_version: str = "unknown"
    taxonomy_version: str = "traffic.vehicle.v1"
    prompt_version: str = "unknown"
    evidence_refs: tuple[str, ...] = ()
    source_service: str = "unknown"
    created_at: str = field(default_factory=_now)

    def __post_init__(self) -> None:
        if not self.session_id or not self.canonical_track_id:
            raise ValueError("session_id and canonical_track_id are required")
        if self.frame_id is not None and self.frame_id < 0:
            raise ValueError("frame_id must be non-negative")


@dataclass(frozen=True)
class PersistentObject:
    persistent_object_id: str
    class_label: str = "unknown"
    fine_label: str = "unknown"
    attributes: dict[str, Any] = field(default_factory=dict)
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    taxonomy_version: str = "traffic.vehicle.v1"
    evidence_refs: tuple[str, ...] = ()
    verified_by: str | None = None
    verified_at: str | None = None
    invalidated_at: str | None = None
    deleted_at: str | None = None
    retention_until: str | None = None
    revision: int = 1
    created_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)
    schema_version: str = OBJECT_MEMORY_SCHEMA_VERSION

    def __post_init__(self) -> None:
        if not self.persistent_object_id or ":t" in self.persistent_object_id:
            raise ValueError("persistent_object_id must be opaque and distinct from track IDs")
        if self.revision < 1 or self.schema_version != OBJECT_MEMORY_SCHEMA_VERSION:
            raise ValueError("invalid persistent object contract")
        if self.verification_status is VerificationStatus.VERIFIED:
            if not self.evidence_refs or not self.verified_by or not self.verified_at:
                raise ValueError("verified memory requires evidence, reviewer, and timestamp")
        if self.verification_status is VerificationStatus.INVALIDATED and not self.invalidated_at:
            raise ValueError("invalidated memory requires invalidated_at")


@dataclass(frozen=True)
class ObjectObservation:
    observation_id: str
    provenance: Provenance
    processing_status: ProcessingStatus = ProcessingStatus.CANDIDATE
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    persistent_object_id: str | None = None
    class_label: str = "unknown"
    fine_label: str = "unknown"
    confidence: float = 0.0
    uncertainty: float = 1.0
    label_revision: int = 1
    embedding_ref: str | None = None
    created_at: str = field(default_factory=_now)
    schema_version: str = OBJECT_MEMORY_SCHEMA_VERSION

    def __post_init__(self) -> None:
        if not self.observation_id or self.schema_version != OBJECT_MEMORY_SCHEMA_VERSION:
            raise ValueError("invalid observation contract")
        _unit(self.confidence, "confidence")
        _unit(self.uncertainty, "uncertainty")
        if self.label_revision < 1:
            raise ValueError("label_revision must be positive")
        if self.verification_status is VerificationStatus.VERIFIED:
            raise ValueError("observations cannot self-promote to verified")


@dataclass(frozen=True)
class SemanticMemory:
    memory_id: str
    object_id: str
    value: dict[str, Any]
    provenance: Provenance
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    schema_version: str = OBJECT_MEMORY_SCHEMA_VERSION


@dataclass(frozen=True)
class ConceptMemory:
    concept_id: str
    name: str
    taxonomy_version: str
    provenance: Provenance
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    schema_version: str = OBJECT_MEMORY_SCHEMA_VERSION


@dataclass(frozen=True)
class VerificationEvent:
    event_id: str
    persistent_object_id: str
    from_status: VerificationStatus
    to_status: VerificationStatus
    actor: str
    reason: str
    evidence_refs: tuple[str, ...] = ()
    occurred_at: str = field(default_factory=_now)
    schema_version: str = OBJECT_MEMORY_SCHEMA_VERSION

    def __post_init__(self) -> None:
        if not self.actor or not self.reason:
            raise ValueError("verification actor and reason are required")
        if self.to_status is VerificationStatus.VERIFIED and not self.evidence_refs:
            raise ValueError("verification requires evidence_refs")


@dataclass(frozen=True)
class CandidateLink:
    link_id: str
    session_id: str
    canonical_track_id: str
    target_persistent_object_id: str
    similarity_score: float
    status: LinkStatus = LinkStatus.PROPOSED
    cross_session: bool = True
    evidence_refs: tuple[str, ...] = ()
    reason_codes: tuple[str, ...] = ()
    proposed_at: str = field(default_factory=_now)
    reviewed_at: str | None = None
    reviewed_by: str | None = None
    schema_version: str = OBJECT_MEMORY_SCHEMA_VERSION

    def __post_init__(self) -> None:
        _unit(self.similarity_score, "similarity_score")
        if self.status is LinkStatus.VERIFIED and not self.reviewed_by:
            raise ValueError("verified link requires reviewer")


@dataclass(frozen=True)
class RetrievalRecord:
    rank: int
    persistent_object_id: str
    similarity_score: float
    verification_status: VerificationStatus
    class_label: str
    fine_label: str
    attributes: dict[str, Any]
    evidence_refs: tuple[str, ...]
    provenance: Provenance
    disclaimer: str = "similarity_hint_not_ground_truth"
    schema_version: str = RETRIEVAL_CONTRACT_SCHEMA_VERSION

    def __post_init__(self) -> None:
        _unit(self.similarity_score, "similarity_score")
        if self.verification_status is not VerificationStatus.VERIFIED:
            raise ValueError("retrieval records must be verified")
        if self.disclaimer != "similarity_hint_not_ground_truth":
            raise ValueError("retrieval disclaimer is mandatory")


@dataclass(frozen=True)
class RAGContext:
    request_id: str
    session_id: str
    canonical_track_id: str
    records: tuple[RetrievalRecord, ...] = ()
    rendered_context: str = ""
    truncated_count: int = 0
    dropped_unverified_count: int = 0
    max_chars: int = 2048
    context_digest: str = ""
    degraded: bool = False
    schema_version: str = RETRIEVAL_CONTRACT_SCHEMA_VERSION

    def __post_init__(self) -> None:
        if len(self.rendered_context) > self.max_chars:
            raise ValueError("RAG context exceeds max_chars")
        if self.context_digest:
            payload = self.rendered_context.encode("utf-8")
            if self.context_digest != hashlib.sha256(payload).hexdigest():
                raise ValueError("context_digest does not match rendered context")


def transition_allowed(current: VerificationStatus, target: VerificationStatus) -> bool:
    return (current, target) in {
        (VerificationStatus.UNVERIFIED, VerificationStatus.HUMAN_REVIEWED),
        (VerificationStatus.UNVERIFIED, VerificationStatus.VERIFIED),
        (VerificationStatus.HUMAN_REVIEWED, VerificationStatus.VERIFIED),
        (VerificationStatus.UNVERIFIED, VerificationStatus.INVALIDATED),
        (VerificationStatus.HUMAN_REVIEWED, VerificationStatus.INVALIDATED),
        (VerificationStatus.VERIFIED, VerificationStatus.INVALIDATED),
    }


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
