"""Offline training backend boundary; no real backend is enabled by default."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from .contracts import DatasetSnapshot, ModelArtifact, TrainingRun


class TrainingBackend(Protocol):
    backend_name: str
    def validate_config(self, config: dict[str, Any]) -> None: ...
    def train(self, dataset_snapshot: DatasetSnapshot, config: dict[str, Any]) -> TrainingRun: ...
    def evaluate(self, artifact: ModelArtifact, benchmark: dict[str, Any]) -> dict[str, Any]: ...
    def package(self, run: TrainingRun) -> ModelArtifact: ...


@dataclass(frozen=True)
class TrainingPlan:
    backend_name: str = "pending"
    status: str = "TRAINING_BACKEND_PENDING"
    reason: str = "No production training backend is selected"


class DryRunTrainingBackend:
    backend_name = "dry-run"

    def validate_config(self, config: dict[str, Any]) -> None:
        if not config.get("random_seed") is not None and config.get("random_seed") is None:
            raise ValueError("random_seed is required")

    def train(self, dataset_snapshot: DatasetSnapshot, config: dict[str, Any]) -> TrainingRun:
        self.validate_config(config)
        return TrainingRun(
            training_run_id=str(config.get("training_run_id", "dry-run")),
            dataset_snapshot_id=dataset_snapshot.snapshot_id,
            base_model_id=str(config.get("base_model_id", "pending")),
            base_model_hash=str(config.get("base_model_hash", "dry-run")),
            code_commit=str(config.get("code_commit", "unknown")),
            config_hash=str(config.get("config_hash", "dry-run")),
            random_seed=int(config["random_seed"]),
            environment_manifest=dict(config.get("environment_manifest", {})),
            framework_versions=dict(config.get("framework_versions", {})),
            hardware=dict(config.get("hardware", {})),
            status="dry_run",
        )

    def evaluate(self, artifact: ModelArtifact, benchmark: dict[str, Any]) -> dict[str, Any]:
        return {"status": "TRAINING_BACKEND_PENDING", "model_id": artifact.model_id}

    def package(self, run: TrainingRun) -> ModelArtifact:
        raise RuntimeError("dry-run backend cannot package a production artifact")
