"""Immutable deterministic dataset snapshot reports."""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from typing import Iterable

from .contracts import DatasetSnapshot, LearningSample, canonical_digest
from .curation import CurationReport, curate_samples, split_leakage


def build_snapshot(
    samples: Iterable[LearningSample],
    *,
    dataset_id: str,
    dataset_version: str,
    creation_commit: str,
    output_dir: str | Path,
    taxonomy_version: str = "traffic.vehicle.v1",
    assignments: dict[str, str] | None = None,
    force_research: bool = False,
    overwrite: bool = False,
) -> tuple[DatasetSnapshot | None, CurationReport]:
    materialized = tuple(samples)
    report = curate_samples(materialized, taxonomy_version=taxonomy_version, force_research=force_research)
    assignments = assignments or {item.sample_id: "train" for item in report.accepted}
    leakage = split_leakage(report.accepted, assignments)
    rejected = tuple(report.rejected) + leakage
    passed = report.passed and not leakage
    if not passed and not force_research:
        return None, CurationReport(report.accepted, rejected, report.duplicate_count, report.leakage_count + len(leakage), False, False)
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    manifest_path = destination / "dataset_manifest.json"
    if manifest_path.exists() and not overwrite:
        raise ValueError(f"snapshot already exists: {destination}")
    split_counts = {split: sum(assignments.get(item.sample_id) == split for item in report.accepted) for split in ("train", "validation", "test")}
    sample_payloads = [{**asdict(item), "verification_status": item.verification_status.value} for item in report.accepted]
    manifest_payload = {"schema_version": "dataset_snapshot.v1", "samples": sample_payloads, "assignments": assignments}
    manifest_hash = canonical_digest(manifest_payload)
    quality_payload = {"accepted": len(report.accepted), "rejected": len(rejected), "passed": passed, "research_only": force_research}
    leakage_payload = {"violations": [asdict(item) for item in leakage]}
    (destination / "dataset_manifest.json").write_text(json.dumps({**manifest_payload, "manifest_hash": manifest_hash}, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    (destination / "quality_report.json").write_text(json.dumps(quality_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (destination / "leakage_report.json").write_text(json.dumps(leakage_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (destination / "rejected_samples.json").write_text(json.dumps([asdict(item) for item in rejected], indent=2, sort_keys=True) + "\n", encoding="utf-8")
    snapshot = DatasetSnapshot(
        dataset_id=dataset_id, dataset_version=dataset_version, snapshot_id=f"{dataset_id}:{dataset_version}",
        sample_count=len(report.accepted), split_policy={"keys": ["video_id", "camera_id", "session_id"]},
        split_counts=split_counts, source_hashes=tuple(sorted(item.content_hash for item in report.accepted)),
        annotation_version="annotation_review.v1", taxonomy_version=taxonomy_version, creation_commit=creation_commit,
        manifest_hash=manifest_hash, quality_report_hash=canonical_digest(quality_payload),
        leakage_report_hash=canonical_digest(leakage_payload), license="approved", research_only=force_research,
    )
    return snapshot, CurationReport(report.accepted, rejected, report.duplicate_count, report.leakage_count + len(leakage), passed, force_research)
