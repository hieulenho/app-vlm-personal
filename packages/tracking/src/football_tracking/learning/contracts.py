"""Versioned offline learning, artifact, and promotion contracts."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
import hashlib
import json
import math
from typing import Any

LEARNING_SAMPLE_SCHEMA_VERSION = "learning_sample.v1"
DATASET_SNAPSHOT_SCHEMA_VERSION = "dataset_snapshot.v1"
ANNOTATION_REVIEW_SCHEMA_VERSION = "annotation_review.v1"
TRAINING_RUN_SCHEMA_VERSION = "training_run.v1"
MODEL_ARTIFACT_SCHEMA_VERSION = "model_artifact.v1"
MODEL_PROMOTION_SCHEMA_VERSION = "model_promotion.v1"
MODEL_CARD_SCHEMA_VERSION = "model_card.v1"
DATA_CARD_SCHEMA_VERSION = "data_card.v1"


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()


def _unit(value: float, name: str) -> float:
    value = float(value)
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"{name} must be finite and in [0,1]")
    return value


class VerificationStatus(str, Enum):
    HUMAN_REVIEWED = "human_reviewed"
    VERIFIED = "verified"
    UNVERIFIED = "unverified"
    INVALIDATED = "invalidated"


class ArtifactStage(str, Enum):
    CANDIDATE = "candidate"
    VALIDATED = "validated"
    STAGING = "staging"
    CANARY = "canary"
    PRODUCTION = "production"
    REJECTED = "rejected"
    DEPRECATED = "deprecated"
    ROLLED_BACK = "rolled_back"


@dataclass(frozen=True)
class LearningSample:
    sample_id: str
    observation_id: str
    session_id: str
    canonical_track_id: str
    frame_id: int
    source_id: str
    camera_id: str
    video_id: str
    evidence_refs: tuple[str, ...]
    content_hash: str
    parent_class: str
    subtype: str = "unknown"
    color: str = "unknown"
    attributes: dict[str, Any] = field(default_factory=dict)
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    reviewer: str | None = None
    reviewed_at: str | None = None
    annotation_version: str = "unknown"
    taxonomy_version: str = "traffic.vehicle.v1"
    prompt_version: str = "unknown"
    source_model: str = "unknown"
    source_provider: str = "unknown"
    source_confidence: float = 0.0
    source_uncertainty: float = 1.0
    created_at: str = "2026-01-01T00:00:00+00:00"
    schema_version: str = LEARNING_SAMPLE_SCHEMA_VERSION

    def __post_init__(self) -> None:
        if self.schema_version != LEARNING_SAMPLE_SCHEMA_VERSION or not self.sample_id or not self.observation_id:
            raise ValueError("invalid learning sample identity/schema")
        if not self.session_id or not self.canonical_track_id or not self.source_id or not self.video_id or not self.camera_id:
            raise ValueError("learning sample provenance is incomplete")
        if not self.evidence_refs or not self.content_hash or not self.parent_class:
            raise ValueError("learning sample requires evidence, hash, and label")
        _unit(self.source_confidence, "source_confidence")
        _unit(self.source_uncertainty, "source_uncertainty")
        if self.verification_status is VerificationStatus.VERIFIED and (not self.reviewer or not self.reviewed_at):
            raise ValueError("verified samples require reviewer and review timestamp")
        if self.frame_id < 0:
            raise ValueError("frame_id must be non-negative")


@dataclass(frozen=True)
class DatasetSnapshot:
    dataset_id: str
    dataset_version: str
    snapshot_id: str
    sample_count: int
    split_policy: dict[str, Any]
    split_counts: dict[str, int]
    source_hashes: tuple[str, ...]
    annotation_version: str
    taxonomy_version: str
    creation_commit: str
    manifest_hash: str
    quality_report_hash: str
    leakage_report_hash: str
    license: str
    research_only: bool = False
    created_at: str = field(default_factory=_now)
    schema_version: str = DATASET_SNAPSHOT_SCHEMA_VERSION

    def __post_init__(self) -> None:
        if self.schema_version != DATASET_SNAPSHOT_SCHEMA_VERSION or not self.dataset_id or not self.snapshot_id:
            raise ValueError("invalid dataset snapshot identity/schema")
        if self.sample_count < 1 or sum(self.split_counts.values()) != self.sample_count:
            raise ValueError("dataset snapshot counts are invalid")
        if not self.manifest_hash or not self.quality_report_hash or not self.leakage_report_hash:
            raise ValueError("dataset snapshot requires immutable report hashes")
        if not self.creation_commit or not self.license:
            raise ValueError("dataset snapshot provenance/license is required")


@dataclass(frozen=True)
class AnnotationReview:
    review_id: str
    sample_id: str
    actor: str
    status: VerificationStatus
    reason: str
    evidence_refs: tuple[str, ...]
    annotation_version: str
    reviewed_at: str = field(default_factory=_now)
    schema_version: str = ANNOTATION_REVIEW_SCHEMA_VERSION

    def __post_init__(self) -> None:
        if self.schema_version != ANNOTATION_REVIEW_SCHEMA_VERSION or not self.actor or not self.reason or not self.evidence_refs:
            raise ValueError("review requires actor, reason, and evidence")


@dataclass(frozen=True)
class TrainingRun:
    training_run_id: str
    dataset_snapshot_id: str
    base_model_id: str
    base_model_hash: str
    code_commit: str
    config_hash: str
    random_seed: int
    environment_manifest: dict[str, Any]
    framework_versions: dict[str, str]
    hardware: dict[str, Any]
    status: str
    metrics: dict[str, float] = field(default_factory=dict)
    artifact_references: tuple[str, ...] = ()
    failure_reason: str | None = None
    started_at: str = field(default_factory=_now)
    ended_at: str | None = None
    schema_version: str = TRAINING_RUN_SCHEMA_VERSION

    def __post_init__(self) -> None:
        if self.schema_version != TRAINING_RUN_SCHEMA_VERSION or not self.training_run_id or not self.dataset_snapshot_id:
            raise ValueError("invalid training run identity/schema")
        if self.random_seed < 0 or not self.base_model_hash or not self.code_commit or not self.config_hash:
            raise ValueError("training reproducibility metadata is incomplete")
        if self.status == "failed" and not self.failure_reason:
            raise ValueError("failed training run requires failure reason")


@dataclass(frozen=True)
class ModelArtifact:
    model_id: str
    model_version: str
    artifact_hash: str
    artifact_uri: str
    model_family: str
    provider: str
    task: str
    taxonomy_version: str
    prompt_version: str
    dataset_snapshot_id: str
    training_run_id: str
    license: str
    metrics: dict[str, float]
    resource_envelope: dict[str, Any]
    status: ArtifactStage = ArtifactStage.CANDIDATE
    rollback_target: str | None = None
    created_at: str = field(default_factory=_now)
    schema_version: str = MODEL_ARTIFACT_SCHEMA_VERSION

    def __post_init__(self) -> None:
        if self.schema_version != MODEL_ARTIFACT_SCHEMA_VERSION or not self.model_id or not self.model_version:
            raise ValueError("invalid model artifact identity/schema")
        if not self.artifact_hash or not self.artifact_uri or not self.dataset_snapshot_id or not self.training_run_id or not self.license:
            raise ValueError("model artifact provenance is incomplete")
        if self.status is ArtifactStage.PRODUCTION and not self.rollback_target:
            raise ValueError("production artifact requires rollback target")


@dataclass(frozen=True)
class PromotionRecord:
    promotion_id: str
    model_id: str
    from_stage: ArtifactStage
    to_stage: ArtifactStage
    approval_actor: str
    approval_reason: str
    benchmark_evidence: tuple[str, ...]
    rollback_target: str | None
    created_at: str = field(default_factory=_now)
    schema_version: str = MODEL_PROMOTION_SCHEMA_VERSION

    def __post_init__(self) -> None:
        if self.schema_version != MODEL_PROMOTION_SCHEMA_VERSION or not self.approval_actor or not self.approval_reason or not self.benchmark_evidence:
            raise ValueError("promotion requires actor, reason, and benchmark evidence")
        if self.to_stage is ArtifactStage.PRODUCTION and not self.rollback_target:
            raise ValueError("production promotion requires rollback target")


@dataclass(frozen=True)
class ModelCard:
    model_id: str
    model_version: str
    model_family: str
    dataset_snapshot_id: str
    taxonomy_version: str
    metrics: dict[str, float]
    license: str
    intended_use: str
    prohibited_use: str
    known_limitations: tuple[str, ...]
    artifact_hash: str
    rollback_target: str | None
    schema_version: str = MODEL_CARD_SCHEMA_VERSION


@dataclass(frozen=True)
class DataCard:
    dataset_id: str
    dataset_version: str
    source: str
    annotation_policy: str
    taxonomy_version: str
    split_policy: dict[str, Any]
    license: str
    known_bias: tuple[str, ...]
    intended_use: str
    prohibited_use: str
    manifest_hash: str
    schema_version: str = DATA_CARD_SCHEMA_VERSION


def canonical_digest(value: Any) -> str:
    return _hash(value)
