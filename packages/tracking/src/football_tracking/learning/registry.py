"""Offline file registry with explicit, audited model lifecycle transitions."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import json
import hashlib
import os
import tempfile
from typing import Iterable

from .contracts import ArtifactStage, ModelArtifact, PromotionRecord

_ALLOWED = {
    ArtifactStage.CANDIDATE: {ArtifactStage.VALIDATED, ArtifactStage.REJECTED},
    ArtifactStage.VALIDATED: {ArtifactStage.STAGING, ArtifactStage.REJECTED},
    ArtifactStage.STAGING: {ArtifactStage.CANARY, ArtifactStage.REJECTED},
    ArtifactStage.CANARY: {ArtifactStage.PRODUCTION, ArtifactStage.REJECTED},
    ArtifactStage.PRODUCTION: {ArtifactStage.DEPRECATED, ArtifactStage.ROLLED_BACK},
    ArtifactStage.DEPRECATED: set(),
    ArtifactStage.REJECTED: set(),
    ArtifactStage.ROLLED_BACK: {ArtifactStage.DEPRECATED},
}


class FileModelRegistry:
    """Small offline registry; explicitly not a production registry."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._artifacts: dict[str, ModelArtifact] = {}
        self._promotions: list[PromotionRecord] = []
        self._active: dict[str, str] = {}
        self._load()

    @property
    def production_pending(self) -> bool:
        return True

    def _load(self) -> None:
        if not self.path.exists():
            return
        data = json.loads(self.path.read_text(encoding="utf-8"))
        for payload in data.get("artifacts", []):
            payload["status"] = ArtifactStage(payload["status"])
            self._artifacts[payload["model_id"]] = ModelArtifact(**payload)
        self._active = dict(data.get("active", {}))
        self._promotions = [
            PromotionRecord(
                promotion_id=item["promotion_id"],
                model_id=item["model_id"],
                from_stage=ArtifactStage(item["from_stage"]),
                to_stage=ArtifactStage(item["to_stage"]),
                actor=item["actor"],
                reason=item["reason"],
                benchmark_evidence=tuple(item.get("benchmark_evidence", ())),
                rollback_target=item.get("rollback_target"),
            )
            for item in data.get("promotions", [])
        ]

    def _save(self) -> None:
        payload = {
            "schema_version": "model_registry.v1",
            "production_pending": True,
            "artifacts": [{**item.__dict__, "status": item.status.value} for item in self._artifacts.values()],
            "promotions": [
                {**item.__dict__, "from_stage": item.from_stage.value, "to_stage": item.to_stage.value,
                 "benchmark_evidence": list(item.benchmark_evidence)}
                for item in self._promotions
            ],
            "active": dict(self._active),
        }
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(json.dumps(payload, sort_keys=True, indent=2, default=str) + "\n", encoding="utf-8")
        temporary.replace(self.path)

    def register(self, artifact: ModelArtifact) -> ModelArtifact:
        existing = self._artifacts.get(artifact.model_id)
        if existing is not None and existing.artifact_hash != artifact.artifact_hash:
            raise ValueError("immutable model_id cannot be overwritten")
        self._artifacts[artifact.model_id] = artifact
        self._save()
        return artifact

    def get(self, model_id: str) -> ModelArtifact | None:
        return self._artifacts.get(model_id)

    def list(self) -> tuple[ModelArtifact, ...]:
        return tuple(self._artifacts[key] for key in sorted(self._artifacts))

    def transition(self, model_id: str, target: ArtifactStage, *, actor: str, reason: str, benchmark_evidence: tuple[str, ...], rollback_target: str | None = None) -> PromotionRecord:
        artifact = self._artifacts[model_id]
        if not actor or not reason or not benchmark_evidence:
            raise ValueError("registry transition requires actor, reason, and evidence")
        if target not in _ALLOWED[artifact.status]:
            raise ValueError(f"invalid registry transition: {artifact.status.value} -> {target.value}")
        if target is ArtifactStage.PRODUCTION and (not rollback_target or rollback_target not in self._artifacts):
            raise ValueError("production transition requires an existing rollback target")
        record = PromotionRecord(f"promotion:{model_id}:{len(self._promotions) + 1}", model_id, artifact.status, target, actor, reason, benchmark_evidence, rollback_target)
        updated = replace(artifact, status=target, rollback_target=rollback_target or artifact.rollback_target)
        self._artifacts[model_id] = updated
        if target is ArtifactStage.PRODUCTION:
            self._active[artifact.task] = model_id
        self._promotions.append(record)
        self._save()
        return record

    def active(self, task: str) -> ModelArtifact | None:
        model_id = self._active.get(task)
        return self._artifacts.get(model_id) if model_id else None

    def rollback(self, task: str, *, actor: str, reason: str, benchmark_evidence: tuple[str, ...]) -> PromotionRecord:
        current = self.active(task)
        if current is None or not current.rollback_target:
            raise ValueError("no rollback target is configured")
        target = self._artifacts.get(current.rollback_target)
        if target is None or target.status not in {ArtifactStage.PRODUCTION, ArtifactStage.DEPRECATED}:
            raise ValueError("rollback target is unavailable")
        record = self.transition(current.model_id, ArtifactStage.ROLLED_BACK, actor=actor, reason=reason, benchmark_evidence=benchmark_evidence, rollback_target=target.model_id)
        self._active[task] = target.model_id
        self._save()
        return record
