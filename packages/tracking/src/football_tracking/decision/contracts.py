"""Versioned, traceable contracts for rule-based decisions."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
import hashlib
import json
import math
from typing import Any, Mapping

from football_tracking.contracts import EventStatus

DECISION_CONTRACT_SCHEMA_VERSION = "decision_contract.v1"
DECISION_POLICY_SCHEMA_VERSION = "decision_policy.v1"
DECISION_TRACE_SCHEMA_VERSION = "decision_trace.v1"


class DecisionAction(str, Enum):
    ACCEPT = "accept"
    RETRY_EVIDENCE = "retry_evidence"
    REQUEST_SEMANTIC = "request_semantic"
    REQUEST_LOCATOR = "request_locator"
    CANDIDATE = "candidate"
    UNKNOWN = "unknown"
    REJECT = "reject"
    VERIFY = "verify"
    STALE = "stale"
    DEFER = "defer"


class DecisionReasonCode(str, Enum):
    EVIDENCE_INSUFFICIENT = "EVIDENCE_INSUFFICIENT"
    SEMANTIC_CONFIDENCE_LOW = "SEMANTIC_CONFIDENCE_LOW"
    SEMANTIC_UNKNOWN = "SEMANTIC_UNKNOWN"
    SEMANTIC_ACCEPTED = "SEMANTIC_ACCEPTED"
    RETRIEVAL_VERIFIED_MATCH = "RETRIEVAL_VERIFIED_MATCH"
    RETRIEVAL_EMPTY = "RETRIEVAL_EMPTY"
    RETRIEVAL_AMBIGUOUS = "RETRIEVAL_AMBIGUOUS"
    IDENTITY_UNCERTAIN = "IDENTITY_UNCERTAIN"
    IDENTITY_REATTACHED = "IDENTITY_REATTACHED"
    TAXONOMY_MISMATCH = "TAXONOMY_MISMATCH"
    PROVIDER_UNAVAILABLE = "PROVIDER_UNAVAILABLE"
    QUEUE_OVERLOAD = "QUEUE_OVERLOAD"
    RESOURCE_LIMIT = "RESOURCE_LIMIT"
    TIMEOUT = "TIMEOUT"
    STALE_GENERATION = "STALE_GENERATION"
    STALE_EVIDENCE = "STALE_EVIDENCE"
    RETRY_LIMIT = "RETRY_LIMIT"
    HUMAN_REVIEW_REQUIRED = "HUMAN_REVIEW_REQUIRED"
    LICENSE_RESTRICTED = "LICENSE_RESTRICTED"
    INVALID_INPUT = "INVALID_INPUT"
    PARSE_ERROR = "PARSE_ERROR"
    PROVIDER_ERROR = "PROVIDER_ERROR"
    SIGNAL_CONFLICT = "SIGNAL_CONFLICT"
    AMBIGUOUS_MARGIN = "AMBIGUOUS_MARGIN"
    DECISION_ACCEPTED = "DECISION_ACCEPTED"
    CANCELLED = "CANCELLED"


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _unit(value: float, name: str) -> float:
    value = float(value)
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be finite and in [0, 1]")
    return value


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


@dataclass(frozen=True)
class EvidenceSnapshot:
    evidence_id: str
    status: str = "selected"
    quality_score: float = 0.0
    frame_id: int = 0
    source_frame_age: int = 0
    revision: int = 1
    image_hash: str = ""

    def __post_init__(self) -> None:
        if not self.evidence_id or self.status not in {"candidate", "selected", "rejected", "expired", "invalid"}:
            raise ValueError("invalid evidence snapshot")
        _unit(self.quality_score, "quality_score")
        if self.frame_id < 0 or self.source_frame_age < 0 or self.revision < 1:
            raise ValueError("invalid evidence frame metadata")


@dataclass(frozen=True)
class SemanticSnapshot:
    status: EventStatus = EventStatus.UNKNOWN
    class_label: str = "unknown"
    fine_label: str = "unknown"
    confidence: float = 0.0
    uncertainty: float = 1.0
    provider: str = "none"
    model_id: str = "none"
    model_version: str = "unknown"
    taxonomy_version: str = "traffic.vehicle.v1"
    prompt_version: str = "unknown"
    reason_code: str = "OK"
    evidence_refs: tuple[str, ...] = ()
    routing: Mapping[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=_now)

    def __post_init__(self) -> None:
        _unit(self.confidence, "confidence")
        _unit(self.uncertainty, "uncertainty")
        if self.status is EventStatus.VERIFIED and not self.evidence_refs:
            raise ValueError("semantic verified snapshot requires evidence")


@dataclass(frozen=True)
class RetrievalSnapshot:
    persistent_object_id: str
    score: float
    class_label: str
    taxonomy_version: str
    evidence_refs: tuple[str, ...] = ()
    verified: bool = True
    disclaimer: str = "similarity_hint_not_ground_truth"

    def __post_init__(self) -> None:
        _unit(self.score, "retrieval score")
        if not self.persistent_object_id or self.disclaimer != "similarity_hint_not_ground_truth":
            raise ValueError("invalid retrieval snapshot")
        if not self.verified:
            raise ValueError("production decision retrieval must be verified-only")


@dataclass(frozen=True)
class DecisionRequest:
    request_id: str
    correlation_id: str
    session_id: str
    raw_track_id: int | None
    canonical_track_id: str
    frame_id: int
    generation_id: int
    persistent_object_id: str | None = None
    label_revision: int = 1
    evidence: tuple[EvidenceSnapshot, ...] = ()
    semantic: SemanticSnapshot = field(default_factory=SemanticSnapshot)
    retrieval: tuple[RetrievalSnapshot, ...] = ()
    identity_status: str = "new"
    identity_confidence: float = 0.0
    track_age_frames: int = 0
    current_status: EventStatus = EventStatus.PENDING
    previous_decision: "DecisionResult | None" = None
    retry_count: int = 0
    queue_age_ms: float = 0.0
    resource_available: bool = True
    provider_available: bool = True
    provider_license_allowed: bool = True
    timed_out: bool = False
    current_generation_id: int | None = None
    current_session_id: str | None = None
    taxonomy_version: str = "traffic.vehicle.v1"
    created_at: str = field(default_factory=_now)
    schema_version: str = DECISION_CONTRACT_SCHEMA_VERSION

    def __post_init__(self) -> None:
        if self.schema_version != DECISION_CONTRACT_SCHEMA_VERSION or not self.request_id or not self.correlation_id or not self.session_id:
            raise ValueError("invalid decision request identity")
        if not self.canonical_track_id.startswith(f"{self.session_id}:t"):
            raise ValueError("canonical_track_id must be session scoped")
        if self.frame_id < 0 or self.generation_id < 0 or self.track_age_frames < 0 or self.retry_count < 0 or self.label_revision < 1:
            raise ValueError("invalid decision request counters")
        _unit(self.identity_confidence, "identity_confidence")
        if self.current_session_id is not None and self.current_session_id != self.session_id:
            raise ValueError("decision request session mismatch")
        if self.current_generation_id is not None and self.current_generation_id < 0:
            raise ValueError("invalid current generation")
        if self.previous_decision is not None and self.previous_decision.session_id != self.session_id:
            raise ValueError("previous decision session mismatch")


@dataclass(frozen=True)
class RuleEvaluation:
    rule_id: str
    passed: bool
    reason_code: DecisionReasonCode
    detail: str = ""


@dataclass(frozen=True)
class DecisionTrace:
    policy_version: str
    evaluations: tuple[RuleEvaluation, ...]
    selected_action: DecisionAction
    reason_codes: tuple[DecisionReasonCode, ...]
    input_summary: Mapping[str, Any]
    provider: str
    model_id: str
    memory_refs: tuple[str, ...]
    evidence_refs: tuple[str, ...]
    queue_age_ms: float
    generation_id: int
    created_at: str = field(default_factory=_now)
    schema_version: str = DECISION_TRACE_SCHEMA_VERSION
    digest: str = ""

    def __post_init__(self) -> None:
        if self.schema_version != DECISION_TRACE_SCHEMA_VERSION:
            raise ValueError("invalid trace schema")
        if self.queue_age_ms < 0 or self.generation_id < 0:
            raise ValueError("invalid trace counters")
        if any(len(str(key)) > 64 for key in self.input_summary):
            raise ValueError("trace input summary is unbounded")

    def to_dict(self, *, include_digest: bool = True) -> dict[str, Any]:
        payload = {
            "schema_version": self.schema_version,
            "policy_version": self.policy_version,
            "evaluations": [{"rule_id": item.rule_id, "passed": item.passed, "reason_code": item.reason_code.value, "detail": item.detail} for item in self.evaluations],
            "selected_action": self.selected_action.value,
            "reason_codes": [item.value for item in self.reason_codes],
            "input_summary": dict(self.input_summary),
            "provider": self.provider,
            "model_id": self.model_id,
            "memory_refs": list(self.memory_refs),
            "evidence_refs": list(self.evidence_refs),
            "queue_age_ms": self.queue_age_ms,
            "generation_id": self.generation_id,
        }
        if include_digest:
            payload["digest"] = self.digest or hashlib.sha256(_canonical(payload).encode()).hexdigest()
        return payload


@dataclass(frozen=True)
class DecisionResult:
    decision_id: str
    request_id: str
    session_id: str
    canonical_track_id: str
    generation_id: int
    frame_id: int
    label_revision: int
    action: DecisionAction
    status: EventStatus
    reason_codes: tuple[DecisionReasonCode, ...]
    raw_track_id: int | None = None
    reason_detail: str = ""
    class_label: str = "unknown"
    fine_label: str = "unknown"
    confidence: float = 0.0
    uncertainty: float = 1.0
    accepted: bool = False
    persistent_object_id: str | None = None
    evidence_refs: tuple[str, ...] = ()
    memory_refs: tuple[str, ...] = ()
    provider: str = "none"
    model_id: str = "none"
    model_version: str = "unknown"
    taxonomy_version: str = "traffic.vehicle.v1"
    policy_version: str = "decision_policy.v1"
    fallback_chain: tuple[str, ...] = ()
    retry_count: int = 0
    trace: DecisionTrace | None = None
    created_at: str = field(default_factory=_now)
    completed_at: str = field(default_factory=_now)
    schema_version: str = DECISION_CONTRACT_SCHEMA_VERSION

    def __post_init__(self) -> None:
        if self.schema_version != DECISION_CONTRACT_SCHEMA_VERSION or not self.decision_id or not self.request_id:
            raise ValueError("invalid decision result")
        if self.status is EventStatus.VERIFIED:
            if not self.accepted or not self.evidence_refs or self.class_label.casefold() == "unknown":
                raise ValueError("verified decision requires accepted non-unknown label and evidence")
        elif self.accepted:
            raise ValueError("only verified decisions may be accepted")
        _unit(self.confidence, "confidence")
        _unit(self.uncertainty, "uncertainty")
        if self.generation_id < 0 or self.frame_id < 0 or self.label_revision < 1 or self.retry_count < 0:
            raise ValueError("invalid decision counters")
        if self.persistent_object_id == self.canonical_track_id:
            raise ValueError("persistent identity must remain distinct")

    def digest(self) -> str:
        return hashlib.sha256(_canonical(self.to_dict()).encode()).hexdigest()

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "decision_id": self.decision_id,
            "request_id": self.request_id,
            "session_id": self.session_id,
            "canonical_track_id": self.canonical_track_id,
            "generation_id": self.generation_id,
            "frame_id": self.frame_id,
            "label_revision": self.label_revision,
            "action": self.action.value,
            "status": self.status.value,
            "reason_codes": [code.value for code in self.reason_codes],
            "reason_detail": self.reason_detail,
            "class_label": self.class_label,
            "fine_label": self.fine_label,
            "confidence": self.confidence,
            "uncertainty": self.uncertainty,
            "accepted": self.accepted,
            "persistent_object_id": self.persistent_object_id,
            "evidence_refs": list(self.evidence_refs),
            "memory_refs": list(self.memory_refs),
            "provider": self.provider,
            "model_id": self.model_id,
            "model_version": self.model_version,
            "taxonomy_version": self.taxonomy_version,
            "policy_version": self.policy_version,
            "fallback_chain": list(self.fallback_chain),
            "retry_count": self.retry_count,
            "trace": self.trace.to_dict() if self.trace else None,
        }
