"""Evaluation and promotion safety gates."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .contracts import ArtifactStage, ModelArtifact


@dataclass(frozen=True)
class PromotionGate:
    passed: bool
    reasons: tuple[str, ...]
    research_only: bool = False


def check_promotion_gate(
    artifact: ModelArtifact,
    evaluation: dict[str, Any],
    *,
    rollback_target: ModelArtifact | None,
    approved_license: bool = True,
    explicit_approval: bool = False,
) -> PromotionGate:
    reasons: list[str] = []
    if artifact.status not in {ArtifactStage.CANDIDATE, ArtifactStage.VALIDATED, ArtifactStage.STAGING, ArtifactStage.CANARY}:
        reasons.append("invalid_artifact_stage")
    if evaluation.get("status") != "PASS":
        reasons.append("evaluation_not_pass")
    if evaluation.get("DATA_REQUIRED") or evaluation.get("synthetic_fixture_warning"):
        reasons.append("evaluation_not_production_evidence")
    if not approved_license:
        reasons.append("license_restricted")
    if not explicit_approval:
        reasons.append("human_approval_required")
    if rollback_target is None:
        reasons.append("rollback_target_missing")
    if evaluation.get("resource_regression") or evaluation.get("metric_regression"):
        reasons.append("regression_gate_failed")
    return PromotionGate(not reasons, tuple(reasons), research_only=bool(evaluation.get("synthetic_fixture_warning")))
