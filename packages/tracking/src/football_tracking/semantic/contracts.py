"""Provider-neutral semantic request/result contracts."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
import math
from typing import Any

from football_tracking.contracts import EventStatus

REQUEST_SCHEMA = "semantic_provider_request.v1"
RESULT_SCHEMA = "semantic_provider_result.v1"

class ProviderStatus(str, Enum):
    READY = "ready"; DEGRADED = "degraded"; UNAVAILABLE = "unavailable"; DISABLED = "disabled"; LICENSE_BLOCKED = "license_blocked"
class ReasonCode(str, Enum):
    OK="OK"; PRIMARY_SELECTED="PRIMARY_SELECTED"; EXPLICIT_PROVIDER_SELECTED="EXPLICIT_PROVIDER_SELECTED"; FALLBACK_TO_PRIMARY="FALLBACK_TO_PRIMARY"; FALLBACK_TO_MOCK="FALLBACK_TO_MOCK"; FALLBACK_TO_UNKNOWN="FALLBACK_TO_UNKNOWN"; FEATURE_FLAGGED="FEATURE_FLAGGED"; LICENSE_BLOCKED="LICENSE_BLOCKED"; TRUST_REMOTE_CODE_BLOCKED="TRUST_REMOTE_CODE_BLOCKED"; DEPENDENCY_MISSING="DEPENDENCY_MISSING"; UNSUPPORTED_CAPABILITY="UNSUPPORTED_CAPABILITY"; VRAM_BUDGET_EXCEEDED="VRAM_BUDGET_EXCEEDED"; CO_RESIDENCY_FORBIDDEN="CO_RESIDENCY_FORBIDDEN"; PROVIDER_UNHEALTHY="PROVIDER_UNHEALTHY"; PROVIDER_TIMEOUT="PROVIDER_TIMEOUT"; PROVIDER_ERROR="PROVIDER_ERROR"; PARSE_ERROR="PARSE_ERROR"; QUEUE_FULL="QUEUE_FULL"; COOLDOWN_ACTIVE="COOLDOWN_ACTIVE"; STALE_GENERATION="STALE_GENERATION"; STALE_SESSION="STALE_SESSION"; STALE_REVISION="STALE_REVISION"; EVIDENCE_REJECTED="EVIDENCE_REJECTED"
class TaskType(str, Enum):
    CLASSIFY_ATTRIBUTE="classify_attribute"; PHRASE_GROUNDING="phrase_grounding"; VERIFY_TRACK="verify_track"


def _now() -> str: return datetime.now(UTC).isoformat()
def _unit(value: float, name: str) -> float:
    value=float(value)
    if not math.isfinite(value) or not 0 <= value <= 1: raise ValueError(f"{name} must be in [0,1]")
    return value

@dataclass(frozen=True)
class ProviderCapabilities:
    supported_tasks: tuple[str,...]=(TaskType.CLASSIFY_ATTRIBUTE.value,)
    supports_fine_labels: bool=True; supports_attributes: bool=True; supports_grounding: bool=False
    requires_gpu: bool=True; requires_trust_remote_code: bool=False; estimated_vram_mb: int=0
    license_id: str="unknown"; production_approved: bool=False
    def to_dict(self): return {**self.__dict__, "supported_tasks": list(self.supported_tasks)}
@dataclass(frozen=True)
class ProviderCostProfile:
    relative_cost: float=1.0; expected_latency_ms: int=0; vram_mb: int=0; max_concurrent_jobs: int=1
@dataclass(frozen=True)
class ProviderHealth:
    provider: str; status: ProviderStatus; ready: bool; model_loaded: bool=False
    reason_code: ReasonCode=ReasonCode.OK; detail: str|None=None; checked_at: str=field(default_factory=_now)
    def to_dict(self): return {**self.__dict__, "status": self.status.value, "reason_code": self.reason_code.value}
@dataclass(frozen=True)
class RoutingDecision:
    selected_provider: str; reason_code: ReasonCode; requested_provider: str|None=None
    fallback_used: bool=False; attempted_providers: tuple[str,...]=(); blocked_reasons: tuple[str,...]=()
    def to_dict(self): return {**self.__dict__, "reason_code": self.reason_code.value, "attempted_providers": list(self.attempted_providers), "blocked_reasons": list(self.blocked_reasons)}
@dataclass(frozen=True)
class SemanticProviderRequest:
    request_id: str; session_id: str; canonical_track_id: str; frame_id: int; label_revision: int
    evidence_refs: tuple[str,...]; evidence_frames: tuple[int,...]; image_b64: str
    base_class: str="object"; track_id: int|None=None; raw_track_id: int|None=None; persistent_object_id: str|None=None
    generation_id: int=0; task_type: TaskType=TaskType.CLASSIFY_ATTRIBUTE; variant: str="vlm_qwen2b"
    requested_provider: str|None=None; semantic_task: dict[str,Any]=field(default_factory=dict)
    rag_context: dict[str,Any]|None=None
    taxonomy_version: str="traffic.vehicle.v1"; prompt_version: str="compact.v1"; deadline_ms: int=180000; timestamp: str=field(default_factory=_now)
    schema_version: str=REQUEST_SCHEMA
    def __post_init__(self):
        if self.schema_version != REQUEST_SCHEMA or not self.request_id or not self.session_id or not self.canonical_track_id or not self.image_b64: raise ValueError("invalid provider request")
        if self.frame_id < 1 or self.label_revision < 1: raise ValueError("invalid request frame/revision")
    @classmethod
    def from_wire_payload(cls, payload: dict[str,Any]):
        return cls(request_id=str(payload.get("request_id") or f"{payload.get('session_id','default')}:{payload.get('track_id',0)}:{payload.get('frame_id',0)}"), session_id=str(payload.get("session_id","default")), canonical_track_id=str(payload.get("canonical_track_id") or f"{payload.get('session_id','default')}:t{payload.get('track_id',0)}"), frame_id=int(payload["frame_id"]), label_revision=int(payload.get("label_revision",1)), evidence_refs=tuple(payload.get("evidence_refs") or []), evidence_frames=tuple(payload.get("evidence_frames") or [int(payload["frame_id"])]), image_b64=str(payload["image"]), base_class=str(payload.get("base_class","object")), track_id=payload.get("track_id"), raw_track_id=payload.get("raw_track_id"), generation_id=int(payload.get("generation_id",0)), variant=str(payload.get("variant","vlm_qwen2b")), requested_provider=payload.get("requested_provider"), semantic_task=dict(payload.get("semantic_task") or {}), rag_context=payload.get("rag_context"), taxonomy_version=str(payload.get("taxonomy_version","traffic.vehicle.v1")), prompt_version=str(payload.get("prompt_version","compact.v1")), deadline_ms=int(payload.get("timeout_ms",180000)))
    def to_dict(self): return {**self.__dict__, "task_type": self.task_type.value, "evidence_refs": list(self.evidence_refs), "evidence_frames": list(self.evidence_frames)}

@dataclass(frozen=True)
class SemanticProviderResult:
    request_id: str; session_id: str; canonical_track_id: str; provider: str; model_id: str
    status: EventStatus=EventStatus.UNKNOWN; reason_code: ReasonCode=ReasonCode.OK; accepted: bool=False
    class_label: str="unknown"; fine_label: str="unknown"; attributes: dict[str,Any]=field(default_factory=dict)
    confidence: float=0.0; uncertainty: float=1.0; evidence_refs: tuple[str,...]=(); evidence_frames: tuple[int,...]=()
    frame_id: int=0; track_id: int|None=None; raw_track_id: int|None=None; generation_id: int=0; label_revision: int=1
    model_version: str="unknown"; quantization: str="unknown"; taxonomy_version: str="traffic.vehicle.v1"; prompt_version: str="compact.v1"
    routing: RoutingDecision|None=None; timing: dict[str,Any]=field(default_factory=dict); error_code: str|None=None; detail: str|None=None
    timestamp: str=field(default_factory=_now); completed_at: str=field(default_factory=_now); schema_version: str=RESULT_SCHEMA
    def __post_init__(self):
        if self.schema_version != RESULT_SCHEMA or not self.request_id or not self.session_id or not self.canonical_track_id: raise ValueError("invalid provider result")
        _unit(self.confidence,"confidence"); _unit(self.uncertainty,"uncertainty")
        if self.status is EventStatus.VERIFIED and (not self.evidence_refs or not self.accepted): raise ValueError("verified requires evidence and acceptance")
        if self.status is not EventStatus.VERIFIED and self.accepted: raise ValueError("provider accepted cannot claim verified")
    def to_dict(self):
        return {**self.__dict__, "status": self.status.value, "reason_code": self.reason_code.value, "evidence_refs": list(self.evidence_refs), "evidence_frames": list(self.evidence_frames), "routing": self.routing.to_dict() if self.routing else None}
    def to_service_wire_dict(self, schema_version="vlm.split.v1"):
        out=self.to_dict(); out.update({"schema_version":schema_version,"quantization":self.quantization,"track_id":self.track_id,"frame_id":self.frame_id,"label_revision":self.label_revision,"accepted":self.accepted,"fine_accepted":self.fine_label not in {"","unknown","object"} and self.accepted,"semantic_status":self.status.value,"model_id":self.model_id,"provenance":{"provider":self.provider,"model_id":self.model_id,"model_version":self.model_version,"taxonomy_version":self.taxonomy_version,"prompt_version":self.prompt_version,"evidence_refs":list(self.evidence_refs),"timestamp":self.timestamp},"completed_at":self.completed_at})
        return out
