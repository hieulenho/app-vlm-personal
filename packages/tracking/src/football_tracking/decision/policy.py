"""Deterministic rule-based decision policy."""
from __future__ import annotations

from dataclasses import dataclass, replace
import os
from typing import Any, Mapping

from football_tracking.contracts import EventStatus

from .contracts import (
    DecisionAction,
    DecisionReasonCode,
    DecisionRequest,
    DecisionResult,
    DecisionTrace,
    RuleEvaluation,
)


@dataclass(frozen=True)
class DecisionPolicy:
    version: str = "decision_policy.v1"
    mode: str = "off"
    min_evidence_count: int = 1
    min_evidence_quality: float = 0.25
    max_evidence_age_frames: int = 180
    candidate_confidence: float = 0.45
    accept_confidence: float = 0.75
    max_uncertainty: float = 0.35
    min_identity_confidence: float = 0.50
    min_retrieval_score: float = 0.75
    ambiguity_margin: float = 0.05
    retry_limit: int = 2
    timeout_retry: bool = True
    max_queue_age_ms: float = 5000.0
    require_human_review: bool = True
    taxonomy_version: str = "traffic.vehicle.v1"

    def __post_init__(self) -> None:
        if self.mode not in {"off", "shadow", "enforce"}:
            raise ValueError("decision mode must be off, shadow, or enforce")
        if self.min_evidence_count < 1 or self.max_evidence_age_frames < 0 or self.retry_limit < 0:
            raise ValueError("decision integer bounds are invalid")
        for name in ("min_evidence_quality", "candidate_confidence", "accept_confidence", "max_uncertainty", "min_identity_confidence", "min_retrieval_score", "ambiguity_margin"):
            value = float(getattr(self, name))
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be in [0,1]")
        if self.candidate_confidence > self.accept_confidence or self.max_queue_age_ms < 0:
            raise ValueError("decision thresholds are inconsistent")

    @classmethod
    def from_task(cls, task: Mapping[str, Any] | None = None, *, environ: Mapping[str, str] | None = None, overrides: Mapping[str, Any] | None = None) -> "DecisionPolicy":
        task = dict((task or {}).get("decision") or task or {})
        env = os.environ if environ is None else environ
        values: dict[str, Any] = {}
        fields = {field for field in cls.__dataclass_fields__ if field != "version"}
        for field in fields:
            if field in task:
                values[field] = task[field]
            env_name = f"DECISION_{field.upper()}"
            if env_name in env:
                values[field] = env[env_name]
            if overrides and field in overrides:
                values[field] = overrides[field]
        for field in {"min_evidence_count", "max_evidence_age_frames", "retry_limit"}:
            if field in values:
                values[field] = int(values[field])
        for field in {"min_evidence_quality", "candidate_confidence", "accept_confidence", "max_uncertainty", "min_identity_confidence", "min_retrieval_score", "ambiguity_margin", "max_queue_age_ms"}:
            if field in values:
                values[field] = float(values[field])
        if "require_human_review" in values and isinstance(values["require_human_review"], str):
            values["require_human_review"] = values["require_human_review"].lower() in {"1", "true", "yes"}
        return cls(**values)

    def evaluate(self, request: DecisionRequest) -> DecisionResult:
        evaluations: list[RuleEvaluation] = []
        reasons: list[DecisionReasonCode] = []

        def rule(name: str, passed: bool, reason: DecisionReasonCode, detail: str = "") -> bool:
            evaluations.append(RuleEvaluation(name, passed, reason, detail))
            if not passed and reason not in reasons:
                reasons.append(reason)
            return passed

        stale = request.current_generation_id is not None and request.generation_id != request.current_generation_id
        if stale:
            rule("generation_fence", False, DecisionReasonCode.STALE_GENERATION)
            return self._result(request, DecisionAction.STALE, EventStatus.STALE, reasons, evaluations)
        if request.current_session_id is not None and request.session_id != request.current_session_id:
            rule("session_fence", False, DecisionReasonCode.STALE_GENERATION)
            return self._result(request, DecisionAction.STALE, EventStatus.STALE, reasons, evaluations)
        if request.timed_out:
            rule("timeout", False, DecisionReasonCode.TIMEOUT)
            action = DecisionAction.DEFER if request.retry_count < self.retry_limit and self.timeout_retry else DecisionAction.UNKNOWN
            return self._result(request, action, EventStatus.PENDING if action is DecisionAction.DEFER else EventStatus.UNKNOWN, reasons, evaluations)
        if request.previous_decision is not None and request.previous_decision.generation_id == request.generation_id and request.previous_decision.frame_id > request.frame_id:
            rule("revision_order", False, DecisionReasonCode.STALE_GENERATION)
            return self._result(request, DecisionAction.STALE, EventStatus.STALE, reasons, evaluations)
        if request.retry_count >= self.retry_limit and request.retry_count > 0:
            rule("retry_budget", False, DecisionReasonCode.RETRY_LIMIT)
            return self._result(request, DecisionAction.UNKNOWN, EventStatus.UNKNOWN, reasons, evaluations)
        if not request.provider_license_allowed:
            rule("provider_license", False, DecisionReasonCode.LICENSE_RESTRICTED)
            return self._result(request, DecisionAction.DEFER, EventStatus.PENDING, reasons, evaluations)
        if not request.provider_available:
            rule("provider_health", False, DecisionReasonCode.PROVIDER_UNAVAILABLE)
            return self._result(request, DecisionAction.DEFER, EventStatus.PENDING, reasons, evaluations)
        if not request.resource_available or request.queue_age_ms > self.max_queue_age_ms:
            reason = DecisionReasonCode.RESOURCE_LIMIT if not request.resource_available else DecisionReasonCode.QUEUE_OVERLOAD
            rule("resource_queue", False, reason)
            return self._result(request, DecisionAction.DEFER, EventStatus.PENDING, reasons, evaluations)
        if request.semantic.taxonomy_version != self.taxonomy_version or request.taxonomy_version != self.taxonomy_version:
            rule("taxonomy", False, DecisionReasonCode.TAXONOMY_MISMATCH)
            return self._result(request, DecisionAction.REJECT, EventStatus.REJECTED, reasons, evaluations)
        selected = tuple(item for item in request.evidence if item.status == "selected" and item.source_frame_age <= self.max_evidence_age_frames and item.quality_score >= self.min_evidence_quality)
        evidence_ok = len(selected) >= self.min_evidence_count
        if not evidence_ok:
            rule("evidence_sufficiency", False, DecisionReasonCode.EVIDENCE_INSUFFICIENT)
            action = DecisionAction.RETRY_EVIDENCE if request.retry_count < self.retry_limit else DecisionAction.UNKNOWN
            return self._result(request, action, EventStatus.CANDIDATE if action is DecisionAction.RETRY_EVIDENCE else EventStatus.UNKNOWN, reasons, evaluations)
        rule("evidence_sufficiency", True, DecisionReasonCode.SEMANTIC_ACCEPTED)
        if request.identity_status == "ambiguous" or request.identity_confidence < self.min_identity_confidence:
            rule("identity", False, DecisionReasonCode.IDENTITY_UNCERTAIN)
            return self._result(request, DecisionAction.CANDIDATE, EventStatus.CANDIDATE, reasons, evaluations, evidence=selected)
        if request.semantic.status in {EventStatus.UNKNOWN, EventStatus.REJECTED} or request.semantic.class_label.casefold() == "unknown":
            rule("semantic_presence", False, DecisionReasonCode.SEMANTIC_UNKNOWN)
            return self._result(request, DecisionAction.UNKNOWN, EventStatus.UNKNOWN, reasons, evaluations, evidence=selected)
        if request.semantic.confidence < self.candidate_confidence or request.semantic.uncertainty > self.max_uncertainty:
            rule("semantic_threshold", False, DecisionReasonCode.SEMANTIC_CONFIDENCE_LOW)
            return self._result(request, DecisionAction.CANDIDATE, EventStatus.CANDIDATE, reasons, evaluations, evidence=selected)
        rule("semantic_threshold", True, DecisionReasonCode.SEMANTIC_ACCEPTED)
        memory_refs = tuple(item.persistent_object_id for item in request.retrieval if item.verified and item.score >= self.min_retrieval_score)
        if len(request.retrieval) > 1 and request.retrieval[0].score - request.retrieval[1].score < self.ambiguity_margin:
            rule("retrieval_margin", False, DecisionReasonCode.RETRIEVAL_AMBIGUOUS)
            return self._result(request, DecisionAction.CANDIDATE, EventStatus.CANDIDATE, reasons, evaluations, evidence=selected, memory_refs=memory_refs)
        if memory_refs:
            rule("verified_retrieval", True, DecisionReasonCode.RETRIEVAL_VERIFIED_MATCH)
        else:
            rule("verified_retrieval", True, DecisionReasonCode.RETRIEVAL_EMPTY)
        if self.require_human_review:
            rule("human_review", False, DecisionReasonCode.HUMAN_REVIEW_REQUIRED)
            return self._result(request, DecisionAction.ACCEPT, EventStatus.CANDIDATE, reasons, evaluations, evidence=selected, memory_refs=memory_refs)
        rule("human_review", True, DecisionReasonCode.DECISION_ACCEPTED)
        return self._result(request, DecisionAction.ACCEPT, EventStatus.VERIFIED, reasons, evaluations, evidence=selected, memory_refs=memory_refs, accepted=True)

    def _result(self, request: DecisionRequest, action: DecisionAction, status: EventStatus, reasons: list[DecisionReasonCode], evaluations: list[RuleEvaluation], *, evidence: tuple[EvidenceSnapshot, ...] = (), memory_refs: tuple[str, ...] = (), accepted: bool = False) -> DecisionResult:
        trace = DecisionTrace(self.version, tuple(evaluations), action, tuple(reasons), {"request_id": request.request_id, "session_id": request.session_id, "canonical_track_id": request.canonical_track_id, "frame_id": request.frame_id, "current_status": request.current_status.value}, request.semantic.provider, request.semantic.model_id, memory_refs, tuple(item.evidence_id for item in evidence), request.queue_age_ms, request.generation_id)
        return DecisionResult(decision_id=f"decision:{request.request_id}:{request.frame_id}", request_id=request.request_id, session_id=request.session_id, canonical_track_id=request.canonical_track_id, generation_id=request.generation_id, frame_id=request.frame_id, label_revision=request.label_revision, action=action, status=status, reason_codes=tuple(reasons), raw_track_id=request.raw_track_id, class_label=request.semantic.class_label if status not in {EventStatus.UNKNOWN, EventStatus.REJECTED} else "unknown", fine_label=request.semantic.fine_label, confidence=request.semantic.confidence, uncertainty=request.semantic.uncertainty, accepted=accepted, persistent_object_id=request.persistent_object_id, evidence_refs=tuple(item.evidence_id for item in evidence), memory_refs=memory_refs, provider=request.semantic.provider, model_id=request.semantic.model_id, model_version=request.semantic.model_version, taxonomy_version=request.taxonomy_version, policy_version=self.version, retry_count=request.retry_count, trace=trace)
