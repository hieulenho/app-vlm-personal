"""Offline-only verified learning and model governance boundaries."""
from .contracts import (
    ANNOTATION_REVIEW_SCHEMA_VERSION,
    DATA_CARD_SCHEMA_VERSION,
    DATASET_SNAPSHOT_SCHEMA_VERSION,
    LEARNING_SAMPLE_SCHEMA_VERSION,
    MODEL_ARTIFACT_SCHEMA_VERSION,
    MODEL_CARD_SCHEMA_VERSION,
    MODEL_PROMOTION_SCHEMA_VERSION,
    TRAINING_RUN_SCHEMA_VERSION,
    AnnotationReview,
    ArtifactStage,
    DataCard,
    DatasetSnapshot,
    LearningSample,
    ModelArtifact,
    ModelCard,
    PromotionRecord,
    TrainingRun,
    VerificationStatus,
)
from .curation import CurationReport, Rejection, curate_samples, split_leakage
from .snapshot import build_snapshot
from .training import DryRunTrainingBackend, TrainingBackend, TrainingPlan
from .registry import FileModelRegistry
from .promotion import PromotionGate, check_promotion_gate
from .benchmark import run_learning_benchmark

__all__ = [
    "LEARNING_SAMPLE_SCHEMA_VERSION", "DATASET_SNAPSHOT_SCHEMA_VERSION", "ANNOTATION_REVIEW_SCHEMA_VERSION",
    "TRAINING_RUN_SCHEMA_VERSION", "MODEL_ARTIFACT_SCHEMA_VERSION", "MODEL_PROMOTION_SCHEMA_VERSION",
    "MODEL_CARD_SCHEMA_VERSION", "DATA_CARD_SCHEMA_VERSION", "LearningSample", "DatasetSnapshot",
    "AnnotationReview", "TrainingRun", "ModelArtifact", "PromotionRecord", "ModelCard", "DataCard",
    "VerificationStatus", "ArtifactStage", "CurationReport", "Rejection", "curate_samples", "split_leakage",
    "build_snapshot", "TrainingBackend", "TrainingPlan", "DryRunTrainingBackend", "FileModelRegistry",
    "PromotionGate", "check_promotion_gate", "run_learning_benchmark",
]
