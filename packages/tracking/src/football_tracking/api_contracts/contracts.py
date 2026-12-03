"""Versioned product API, review, observability, and audit envelopes."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
import re
import uuid
from typing import Any

API_CONTRACT_SCHEMA_VERSION = "api_contract.v1"
REVIEW_CONTRACT_SCHEMA_VERSION = "review_contract.v1"
OBSERVABILITY_CONTRACT_SCHEMA_VERSION = "observability_contract.v1"
AUDIT_CONTRACT_SCHEMA_VERSION = "audit_contract.v1"

_CORRELATION = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")


def sanitize_id(value: str | None, *, prefix: str) -> str:
    candidate = str(value or "").strip()
    if not candidate or not _CORRELATION.fullmatch(candidate):
        return f"{prefix}_{uuid.uuid4().hex}"
    return candidate


def now_utc() -> str:
    return datetime.now(UTC).isoformat()


@dataclass(frozen=True)
class ApiError:
    error_code: str
    message: str
    correlation_id: str
    request_id: str
    schema_version: str = API_CONTRACT_SCHEMA_VERSION
    timestamp: str = field(default_factory=now_utc)


@dataclass(frozen=True)
class ApiEnvelope:
    status: str
    data: Any = None
    request_id: str = field(default_factory=lambda: sanitize_id(None, prefix="req"))
    correlation_id: str = field(default_factory=lambda: sanitize_id(None, prefix="corr"))
    session_id: str | None = None
    generation_id: int | None = None
    error: ApiError | None = None
    schema_version: str = API_CONTRACT_SCHEMA_VERSION
    created_at: str = field(default_factory=now_utc)
    completed_at: str | None = None


@dataclass(frozen=True)
class ReviewItem:
    review_id: str
    persistent_object_id: str | None
    observation_id: str | None
    session_id: str
    canonical_track_id: str
    status: str
    revision: int
    evidence_refs: tuple[str, ...]
    semantic_status: str
    decision_status: str | None
    decision_reason_codes: tuple[str, ...]
    provenance: dict[str, Any]
    schema_version: str = REVIEW_CONTRACT_SCHEMA_VERSION


@dataclass(frozen=True)
class ReviewMutation:
    review_id: str
    action: str
    actor: str
    reason: str
    expected_revision: int
    evidence_refs: tuple[str, ...] = ()
    label: dict[str, str] = field(default_factory=dict)
    idempotency_key: str = ""
    request_id: str = ""
    correlation_id: str = ""
    schema_version: str = REVIEW_CONTRACT_SCHEMA_VERSION

    def __post_init__(self) -> None:
        if not self.review_id or not self.action or not self.actor or not self.reason:
            raise ValueError("review mutation requires identity, actor, and reason")
        if self.expected_revision < 1 or not self.idempotency_key:
            raise ValueError("review mutation requires revision and idempotency key")
        if self.action in {"verify", "correct_label"} and not self.evidence_refs:
            raise ValueError("verification changes require evidence_refs")


@dataclass(frozen=True)
class HealthReport:
    service: str
    status: str
    dependencies: dict[str, Any]
    model: dict[str, Any]
    last_error_code: str | None = None
    schema_version: str = OBSERVABILITY_CONTRACT_SCHEMA_VERSION
    timestamp: str = field(default_factory=now_utc)


@dataclass(frozen=True)
class AuditRecord:
    audit_id: str
    action: str
    actor: str
    correlation_id: str
    request_id: str
    entity_type: str
    entity_id: str
    reason: str
    previous_state: dict[str, Any]
    new_state: dict[str, Any]
    evidence_refs: tuple[str, ...] = ()
    schema_version: str = AUDIT_CONTRACT_SCHEMA_VERSION
    created_at: str = field(default_factory=now_utc)
