"""Opt-in decision runtime wrapper for the realtime gateway."""
from __future__ import annotations

import os

from football_tracking.decision import DecisionPolicy
from football_tracking.decision.orchestrator import DecisionOrchestrator


class DecisionRuntime:
    def __init__(self, callback=None) -> None:
        task = {}
        mode = os.environ.get("DECISION_MODE", "off")
        self.policy = DecisionPolicy.from_task(task, environ={**os.environ, "DECISION_MODE": mode})
        self.orchestrator = DecisionOrchestrator(self.policy, max_in_flight=int(os.environ.get("DECISION_MAX_IN_FLIGHT", "2")), callback=callback)

    def submit(self, request):
        return self.orchestrator.submit(request)

    def submit_semantic(self, *, result, session_id: str, generation_id: int, canonical_track_id: str, raw_track_id: int | None = None, evidence_metadata=()):
        from football_tracking.contracts import EventStatus
        from football_tracking.decision import DecisionRequest, EvidenceSnapshot, SemanticSnapshot

        evidence = tuple(
            EvidenceSnapshot(
                str(item.get("evidence_id")),
                status=str(item.get("evidence_status", "candidate")),
                quality_score=float(item.get("quality_score", 0.0)),
                frame_id=int(item.get("frame_id", result.get("frame_id", 0))),
                source_frame_age=max(0, int(result.get("frame_id", 0)) - int(item.get("frame_id", 0))),
            )
            for item in evidence_metadata or ()
            if item.get("evidence_id")
        )
        status = EventStatus(str(result.get("semantic_status", result.get("status", "unknown"))))
        semantic = SemanticSnapshot(
            status=status,
            class_label=str(result.get("class_label", "unknown")),
            fine_label=str(result.get("fine_label", "unknown")),
            confidence=float(result.get("confidence", 0.0)),
            uncertainty=float(result.get("uncertainty", 1.0)),
            provider=str(result.get("provider", "legacy")),
            model_id=str(result.get("model_id", "unknown")),
            model_version=str(result.get("model_version", result.get("model_id", "unknown"))),
            taxonomy_version=str(result.get("taxonomy_version", "traffic.vehicle.v1")),
            prompt_version=str(result.get("prompt_version", "unknown")),
            reason_code=str(result.get("reason_code", "OK")),
            evidence_refs=tuple(result.get("evidence_refs") or ()),
        )
        request = DecisionRequest(
            request_id=str(result.get("request_id") or f"{session_id}:{canonical_track_id}:{result.get('frame_id', 0)}"),
            correlation_id=str(result.get("request_id") or canonical_track_id),
            session_id=session_id,
            raw_track_id=raw_track_id,
            canonical_track_id=canonical_track_id,
            frame_id=int(result.get("frame_id", 0)),
            generation_id=generation_id,
            persistent_object_id=result.get("persistent_object_id"),
            label_revision=int(result.get("label_revision", 1)),
            evidence=evidence,
            semantic=semantic,
            identity_status=str(result.get("identity_status", "continued")),
            identity_confidence=float(result.get("identity_confidence", 1.0)),
            current_generation_id=generation_id,
            taxonomy_version=semantic.taxonomy_version,
            retry_count=int(result.get("retry_count", 0)),
        )
        return self.submit(request)

    def diagnostics(self) -> dict[str, object]:
        return {"mode": self.policy.mode, "policy_version": self.policy.version, **self.orchestrator.diagnostics()}

    def reset(self) -> None:
        self.orchestrator.reset()

    def close(self) -> None:
        self.orchestrator.close()
