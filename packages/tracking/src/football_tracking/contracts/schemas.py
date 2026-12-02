"""Versioned identity and inference event contracts."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import math
from typing import Any


CONTRACT_SCHEMA_VERSION = "vlm.contracts.v1"
DETECTION_SCHEMA_VERSION = "detection.v1"
TRACK_SCHEMA_VERSION = "track.v1"
SEMANTIC_EVIDENCE_SCHEMA_VERSION = "semantic_evidence.v1"
SEMANTIC_LABEL_SCHEMA_VERSION = "semantic_label.v1"
DECISION_SCHEMA_VERSION = "decision.v1"


class ContractError(ValueError):
    """Raised when an inference event violates its contract."""


class EventStatus(str, Enum):
    PENDING = "pending"
    CANDIDATE = "candidate"
    VERIFIED = "verified"
    REJECTED = "rejected"
    UNKNOWN = "unknown"
    STALE = "stale"


class IdentityStatus(str, Enum):
    NEW = "new"
    CONTINUED = "continued"
    REATTACHED = "reattached"
    AMBIGUOUS = "ambiguous"


def _required_text(value: str, name: str) -> str:
    value = str(value).strip()
    if not value:
        raise ContractError(f"{name} must not be empty")
    return value


def _positive_int(value: int, name: str) -> int:
    value = int(value)
    if value <= 0:
        raise ContractError(f"{name} must be positive")
    return value


def _unit(value: float, name: str) -> float:
    value = float(value)
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ContractError(f"{name} must be finite and in [0, 1]")
    return value


def _timestamp(value: str | None) -> str:
    if value is None:
        return datetime.now(timezone.utc).isoformat()
    text = _required_text(value, "timestamp")
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ContractError("timestamp must be ISO-8601") from exc
    if parsed.tzinfo is None:
        raise ContractError("timestamp must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat()


def _bbox(value: Any) -> tuple[float, float, float, float]:
    if not isinstance(value, (list, tuple)) or len(value) != 4:
        raise ContractError("bbox_xyxy must contain four coordinates")
    result = tuple(float(item) for item in value)
    if not all(math.isfinite(item) for item in result) or result[2] <= result[0] or result[3] <= result[1]:
        raise ContractError("bbox_xyxy must be finite with positive dimensions")
    return result


def _base_event(data: dict[str, Any], expected_version: str, frame_required: bool = True) -> dict[str, Any]:
    if data.get("schema_version") != expected_version:
        raise ContractError(f"schema_version must be {expected_version}")
    result = dict(data)
    result["session_id"] = _required_text(result.get("session_id", ""), "session_id")
    if frame_required:
        result["frame_id"] = _positive_int(result.get("frame_id", 0), "frame_id")
    result["timestamp"] = _timestamp(result.get("timestamp"))
    return result


@dataclass(frozen=True)
class DetectionEvent:
    session_id: str
    frame_id: int
    detection_id: str
    bbox_xyxy: tuple[float, float, float, float]
    confidence: float
    class_id: int
    class_name: str
    provider: str
    model_id: str
    model_version: str
    taxonomy_version: str
    timestamp: str = field(default_factory=lambda: _timestamp(None))
    schema_version: str = DETECTION_SCHEMA_VERSION

    def __post_init__(self) -> None:
        _base_event(self.to_dict(), DETECTION_SCHEMA_VERSION)
        object.__setattr__(self, "session_id", _required_text(self.session_id, "session_id"))
        object.__setattr__(self, "frame_id", _positive_int(self.frame_id, "frame_id"))
        object.__setattr__(self, "detection_id", _required_text(self.detection_id, "detection_id"))
        object.__setattr__(self, "bbox_xyxy", _bbox(self.bbox_xyxy))
        object.__setattr__(self, "confidence", _unit(self.confidence, "confidence"))
        object.__setattr__(self, "class_name", _required_text(self.class_name, "class_name"))
        for name in ("provider", "model_id", "model_version", "taxonomy_version"):
            object.__setattr__(self, name, _required_text(getattr(self, name), name))
        object.__setattr__(self, "timestamp", _timestamp(self.timestamp))

    def to_dict(self) -> dict[str, Any]:
        return {**self.__dict__, "bbox_xyxy": list(self.bbox_xyxy)}


@dataclass(frozen=True)
class TrackEvent:
    session_id: str
    frame_id: int
    raw_track_id: int
    canonical_track_id: str
    bbox_xyxy: tuple[float, float, float, float]
    class_id: int
    class_name: str
    provider: str
    model_id: str
    model_version: str
    taxonomy_version: str
    confidence: float | None = None
    identity_status: IdentityStatus = IdentityStatus.NEW
    identity_confidence: float = 1.0
    identity_gap_frames: int = 0
    persistent_object_id: str | None = None
    timestamp: str = field(default_factory=lambda: _timestamp(None))
    schema_version: str = TRACK_SCHEMA_VERSION

    def __post_init__(self) -> None:
        _base_event(self.to_dict(), TRACK_SCHEMA_VERSION)
        object.__setattr__(self, "session_id", _required_text(self.session_id, "session_id"))
        object.__setattr__(self, "frame_id", _positive_int(self.frame_id, "frame_id"))
        object.__setattr__(self, "raw_track_id", _positive_int(self.raw_track_id, "raw_track_id"))
        canonical = _required_text(self.canonical_track_id, "canonical_track_id")
        if not canonical.startswith(f"{self.session_id}:t"):
            raise ContractError("canonical_track_id must be scoped by session_id")
        object.__setattr__(self, "canonical_track_id", canonical)
        object.__setattr__(self, "bbox_xyxy", _bbox(self.bbox_xyxy))
        if self.confidence is not None:
            object.__setattr__(self, "confidence", _unit(self.confidence, "confidence"))
        object.__setattr__(self, "identity_confidence", _unit(self.identity_confidence, "identity_confidence"))
        if int(self.identity_gap_frames) < 0:
            raise ContractError("identity_gap_frames must be non-negative")
        if self.persistent_object_id == canonical:
            raise ContractError("persistent_object_id must not be canonical_track_id")
        for name in ("provider", "model_id", "model_version", "taxonomy_version", "class_name"):
            object.__setattr__(self, name, _required_text(getattr(self, name), name))
        object.__setattr__(self, "timestamp", _timestamp(self.timestamp))

    def to_dict(self) -> dict[str, Any]:
        result = {**self.__dict__, "bbox_xyxy": list(self.bbox_xyxy)}
        result["identity_status"] = self.identity_status.value
        return result


@dataclass(frozen=True)
class SemanticEvidence:
    session_id: str
    frame_id: int
    canonical_track_id: str
    evidence_refs: tuple[str, ...]
    provider: str
    model_id: str
    model_version: str
    taxonomy_version: str
    prompt_version: str
    confidence: float
    uncertainty: float
    status: EventStatus = EventStatus.CANDIDATE
    raw_track_id: int | None = None
    persistent_object_id: str | None = None
    timestamp: str = field(default_factory=lambda: _timestamp(None))
    schema_version: str = SEMANTIC_EVIDENCE_SCHEMA_VERSION

    def __post_init__(self) -> None:
        _base_event(self.to_dict(), SEMANTIC_EVIDENCE_SCHEMA_VERSION)
        object.__setattr__(self, "session_id", _required_text(self.session_id, "session_id"))
        object.__setattr__(self, "canonical_track_id", _required_text(self.canonical_track_id, "canonical_track_id"))
        refs = tuple(_required_text(item, "evidence_ref") for item in self.evidence_refs)
        object.__setattr__(self, "evidence_refs", refs)
        for name in ("provider", "model_id", "model_version", "taxonomy_version", "prompt_version"):
            object.__setattr__(self, name, _required_text(getattr(self, name), name))
        object.__setattr__(self, "confidence", _unit(self.confidence, "confidence"))
        object.__setattr__(self, "uncertainty", _unit(self.uncertainty, "uncertainty"))
        if self.status is EventStatus.VERIFIED and not refs:
            raise ContractError("verified evidence requires evidence_refs")
        object.__setattr__(self, "timestamp", _timestamp(self.timestamp))

    def to_dict(self) -> dict[str, Any]:
        result = {**self.__dict__, "evidence_refs": list(self.evidence_refs)}
        result["status"] = self.status.value
        return result


@dataclass(frozen=True)
class SemanticLabel:
    session_id: str
    frame_id: int
    canonical_track_id: str
    label_revision: int
    provider: str
    model_id: str
    model_version: str
    taxonomy_version: str
    prompt_version: str
    evidence_refs: tuple[str, ...]
    confidence: float
    uncertainty: float
    status: EventStatus
    label: str
    timestamp: str = field(default_factory=lambda: _timestamp(None))
    raw_track_id: int | None = None
    persistent_object_id: str | None = None
    schema_version: str = SEMANTIC_LABEL_SCHEMA_VERSION

    def __post_init__(self) -> None:
        _base_event(self.to_dict(), SEMANTIC_LABEL_SCHEMA_VERSION)
        object.__setattr__(self, "session_id", _required_text(self.session_id, "session_id"))
        object.__setattr__(self, "canonical_track_id", _required_text(self.canonical_track_id, "canonical_track_id"))
        if int(self.label_revision) < 1:
            raise ContractError("label_revision must be >= 1")
        refs = tuple(_required_text(item, "evidence_ref") for item in self.evidence_refs)
        object.__setattr__(self, "evidence_refs", refs)
        for name in ("provider", "model_id", "model_version", "taxonomy_version", "prompt_version", "label"):
            object.__setattr__(self, name, _required_text(getattr(self, name), name))
        object.__setattr__(self, "confidence", _unit(self.confidence, "confidence"))
        object.__setattr__(self, "uncertainty", _unit(self.uncertainty, "uncertainty"))
        if self.status is EventStatus.VERIFIED and not refs:
            raise ContractError("verified label requires evidence_refs")
        object.__setattr__(self, "timestamp", _timestamp(self.timestamp))

    def to_dict(self) -> dict[str, Any]:
        result = {**self.__dict__, "evidence_refs": list(self.evidence_refs)}
        result["status"] = self.status.value
        return result


@dataclass(frozen=True)
class DecisionEvent:
    session_id: str
    frame_id: int
    canonical_track_id: str
    provider: str
    model_id: str
    model_version: str
    taxonomy_version: str
    prompt_version: str
    evidence_refs: tuple[str, ...]
    confidence: float
    uncertainty: float
    status: EventStatus
    timestamp: str = field(default_factory=lambda: _timestamp(None))
    raw_track_id: int | None = None
    persistent_object_id: str | None = None
    schema_version: str = DECISION_SCHEMA_VERSION

    def __post_init__(self) -> None:
        _base_event(self.to_dict(), DECISION_SCHEMA_VERSION)
        object.__setattr__(self, "session_id", _required_text(self.session_id, "session_id"))
        object.__setattr__(self, "canonical_track_id", _required_text(self.canonical_track_id, "canonical_track_id"))
        object.__setattr__(self, "evidence_refs", tuple(_required_text(item, "evidence_ref") for item in self.evidence_refs))
        for name in ("provider", "model_id", "model_version", "taxonomy_version", "prompt_version"):
            object.__setattr__(self, name, _required_text(getattr(self, name), name))
        object.__setattr__(self, "confidence", _unit(self.confidence, "confidence"))
        object.__setattr__(self, "uncertainty", _unit(self.uncertainty, "uncertainty"))
        object.__setattr__(self, "timestamp", _timestamp(self.timestamp))

    def to_dict(self) -> dict[str, Any]:
        result = {**self.__dict__, "evidence_refs": list(self.evidence_refs)}
        result["status"] = self.status.value
        return result


def semantic_update_is_newer(candidate: dict[str, Any], current: dict[str, Any] | None) -> bool:
    """Return whether a semantic result may replace the cached result."""
    if current is None:
        return True
    candidate_revision = int(candidate.get("label_revision", 0))
    current_revision = int(current.get("label_revision", 0))
    if candidate_revision != current_revision:
        return candidate_revision > current_revision
    return str(candidate.get("timestamp", "")) >= str(current.get("timestamp", "")) and int(candidate.get("frame_id", 0)) >= int(current.get("frame_id", 0))
