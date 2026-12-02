"""Versioned dataset and annotation contracts for reproducible evaluation."""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
from typing import Any, Literal

from football_tracking.data.taxonomy import VehicleTaxonomy
from football_tracking.data.schemas import ValidationIssue, ValidationReport

DATASET_SCHEMA_VERSION = "dataset_manifest.v1"
ANNOTATION_SCHEMA_VERSION = "benchmark_annotation.v1"
SPLITS = frozenset({"train", "val", "test"})
ANNOTATION_STATES = frozenset({"verified", "candidate", "unknown", "not_visible", "not_annotated"})


class BenchmarkDatasetError(ValueError):
    """Raised when a benchmark manifest or annotation is malformed."""


@dataclass(frozen=True)
class BenchmarkSequence:
    sequence_id: str
    split: str
    video_id: str
    camera_id: str
    session_id: str
    source_reference: str
    source_sha256: str | None
    frame_count: int
    fps: float
    image_width: int
    image_height: int
    annotation_path: str
    annotation_version: str
    annotation_status: str
    required_files: tuple[str, ...] = ()
    frame_sha256: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "BenchmarkSequence":
        required = ("sequence_id", "split", "video_id", "camera_id", "session_id", "source_reference", "frame_count", "fps", "image_width", "image_height", "annotation_path", "annotation_version", "annotation_status")
        missing = [key for key in required if raw.get(key) in (None, "")]
        if missing:
            raise BenchmarkDatasetError(f"sequence missing required fields: {', '.join(missing)}")
        return cls(
            sequence_id=str(raw["sequence_id"]), split=str(raw["split"]), video_id=str(raw["video_id"]),
            camera_id=str(raw["camera_id"]), session_id=str(raw["session_id"]),
            source_reference=str(raw["source_reference"]), source_sha256=raw.get("source_sha256"),
            frame_count=int(raw["frame_count"]), fps=float(raw["fps"]),
            image_width=int(raw["image_width"]), image_height=int(raw["image_height"]),
            annotation_path=str(raw["annotation_path"]), annotation_version=str(raw["annotation_version"]),
            annotation_status=str(raw["annotation_status"]),
            required_files=tuple(str(item) for item in raw.get("required_files", [])),
            frame_sha256=tuple(str(item) for item in raw.get("frame_sha256", [])),
            tags=tuple(str(item) for item in raw.get("tags", [])),
        )


@dataclass(frozen=True)
class DatasetManifest:
    dataset_id: str
    dataset_version: str
    taxonomy_version: str
    license: str
    provenance: dict[str, Any]
    sequences: tuple[BenchmarkSequence, ...]
    splits: dict[str, tuple[str, ...]]
    source_uri: str | None = None
    taxonomy_path: str | None = None
    split_policy: tuple[str, ...] = ("sequence_id", "video_id", "camera_id", "session_id")
    schema_version: str = DATASET_SCHEMA_VERSION

    @classmethod
    def load(cls, path: str | Path) -> "DatasetManifest":
        file = Path(path).resolve()
        if not file.is_file():
            raise BenchmarkDatasetError(f"dataset manifest does not exist: {file}")
        try:
            if file.suffix.lower() in {".yaml", ".yml"}:
                import yaml
                raw = yaml.safe_load(file.read_text(encoding="utf-8"))
            else:
                raw = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise BenchmarkDatasetError(f"could not read manifest: {file}: {exc}") from exc
        if not isinstance(raw, dict):
            raise BenchmarkDatasetError("dataset manifest root must be a mapping")
        if raw.get("schema_version") != DATASET_SCHEMA_VERSION:
            raise BenchmarkDatasetError(f"schema_version must be {DATASET_SCHEMA_VERSION}")
        sequences = tuple(BenchmarkSequence.from_dict(item) for item in raw.get("sequences", []))
        splits = {name: tuple(str(item) for item in raw.get("splits", {}).get(name, [])) for name in SPLITS}
        return cls(
            dataset_id=str(raw.get("dataset_id", "")), dataset_version=str(raw.get("dataset_version", "")),
            taxonomy_version=str(raw.get("taxonomy_version", "")), license=str(raw.get("license", "")),
            provenance=dict(raw.get("provenance") or {}), sequences=sequences, splits=splits,
            source_uri=raw.get("source_uri"), taxonomy_path=raw.get("taxonomy_path"),
            split_policy=tuple(str(item) for item in raw.get("split_policy", ("sequence_id", "video_id", "camera_id", "session_id"))),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version, "dataset_id": self.dataset_id,
            "dataset_version": self.dataset_version, "taxonomy_version": self.taxonomy_version,
            "taxonomy_path": self.taxonomy_path, "source_uri": self.source_uri, "license": self.license,
            "provenance": self.provenance, "split_policy": list(self.split_policy),
            "splits": {key: list(value) for key, value in sorted(self.splits.items())},
            "sequences": [sequence.__dict__ | {"required_files": list(sequence.required_files), "frame_sha256": list(sequence.frame_sha256), "tags": list(sequence.tags)} for sequence in self.sequences],
        }


def _hash_valid(value: str | None) -> bool:
    return value is None or (len(str(value)) == 64 and all(char in "0123456789abcdefABCDEF" for char in str(value)))


def validate_dataset_manifest(manifest: DatasetManifest, taxonomy: VehicleTaxonomy | None = None, *, require_sources: bool = False) -> ValidationReport:
    report = ValidationReport()
    if not manifest.dataset_id or not manifest.dataset_version or not manifest.taxonomy_version or not manifest.license:
        report.issues.append(ValidationIssue("ERROR", "required_field", "dataset_id, dataset_version, taxonomy_version, and license are required"))
    if taxonomy is not None and manifest.taxonomy_version != taxonomy.taxonomy_version:
        report.issues.append(ValidationIssue("ERROR", "taxonomy_version", f"manifest taxonomy {manifest.taxonomy_version} does not match {taxonomy.taxonomy_version}"))
    seen_ids: set[str] = set()
    by_split: dict[str, list[BenchmarkSequence]] = {name: [] for name in SPLITS}
    for sequence in manifest.sequences:
        if sequence.sequence_id in seen_ids:
            report.issues.append(ValidationIssue("ERROR", "duplicate_sequence", f"duplicate sequence_id: {sequence.sequence_id}", sequence_name=sequence.sequence_id))
        seen_ids.add(sequence.sequence_id)
        if sequence.split not in SPLITS:
            report.issues.append(ValidationIssue("ERROR", "invalid_split", f"invalid split: {sequence.split}", sequence_name=sequence.sequence_id))
        else:
            by_split[sequence.split].append(sequence)
        if sequence.frame_count < 1 or sequence.fps <= 0 or sequence.image_width < 1 or sequence.image_height < 1:
            report.issues.append(ValidationIssue("ERROR", "invalid_dimensions", f"invalid frame/fps/dimensions for {sequence.sequence_id}", sequence_name=sequence.sequence_id))
        if not _hash_valid(sequence.source_sha256) or any(not _hash_valid(value) for value in sequence.frame_sha256):
            report.issues.append(ValidationIssue("ERROR", "invalid_hash", f"invalid SHA-256 for {sequence.sequence_id}", sequence_name=sequence.sequence_id))
        if require_sources:
            source = Path(sequence.source_reference)
            if not source.exists():
                report.issues.append(ValidationIssue("ERROR", "missing_source", f"source does not exist: {source}", sequence_name=sequence.sequence_id))
        if sequence.annotation_status not in {"verified", "candidate", "unknown", "not_annotated"}:
            report.issues.append(ValidationIssue("ERROR", "annotation_status", f"invalid annotation_status: {sequence.annotation_status}", sequence_name=sequence.sequence_id))
    for split in SPLITS:
        declared = set(manifest.splits.get(split, ()))
        actual = {item.sequence_id for item in by_split[split]}
        if declared != actual:
            report.issues.append(ValidationIssue("ERROR", "split_mismatch", f"declared and sequence split differ for {split}"))
    for field_name in manifest.split_policy:
        values: dict[str, str] = {}
        for split, rows in by_split.items():
            for sequence in rows:
                value = getattr(sequence, field_name, None)
                if value in (None, ""):
                    continue
                if value in values and values[value] != split:
                    report.issues.append(ValidationIssue("ERROR", "split_leakage", f"{field_name}={value} appears in {values[value]} and {split}"))
                values[value] = split
    return report


def check_dataset_readiness(manifest: DatasetManifest, *, manifest_dir: str | Path, require_sources: bool = True) -> dict[str, Any]:
    report = validate_dataset_manifest(manifest)
    missing: list[str] = []
    root = Path(manifest_dir)
    if require_sources:
        for sequence in manifest.sequences:
            if not Path(sequence.source_reference).is_absolute() and not (root / sequence.source_reference).exists():
                missing.append(str(root / sequence.source_reference))
            elif not Path(sequence.source_reference).exists():
                missing.append(sequence.source_reference)
    if report.has_errors:
        status = "INVALID"
    elif missing:
        status = "DATA_REQUIRED"
    else:
        status = "READY"
    return {"status": status, "missing": sorted(missing), "validation": report.to_dict()}


def validate_annotation_payload(payload: dict[str, Any], taxonomy: VehicleTaxonomy) -> ValidationReport:
    report = ValidationReport()
    if payload.get("schema_version") != ANNOTATION_SCHEMA_VERSION:
        report.issues.append(ValidationIssue("ERROR", "schema_version", f"schema_version must be {ANNOTATION_SCHEMA_VERSION}"))
    if not payload.get("sequence_id") or payload.get("taxonomy_version") != taxonomy.taxonomy_version:
        report.issues.append(ValidationIssue("ERROR", "annotation_header", "sequence_id and matching taxonomy_version are required"))
    seen: set[tuple[int, str]] = set()
    for frame in payload.get("frames", []):
        frame_id = int(frame.get("frame_id", 0))
        for box in frame.get("boxes", []):
            track_id = str(box.get("ground_truth_track_id", box.get("track_id", "")))
            key = (frame_id, track_id)
            if key in seen:
                report.issues.append(ValidationIssue("ERROR", "duplicate_box", f"duplicate frame/track: {key}"))
            seen.add(key)
            bbox = box.get("bbox_xyxy")
            if not isinstance(bbox, list) or len(bbox) != 4 or bbox[2] <= bbox[0] or bbox[3] <= bbox[1]:
                report.issues.append(ValidationIssue("ERROR", "invalid_bbox", f"invalid bbox at frame {frame_id}"))
            errors = taxonomy.validate_labels(box.get("parent_class", "unknown"), box.get("subtype"), box.get("primary_color", box.get("color")))
            for error in errors:
                report.issues.append(ValidationIssue("ERROR", "taxonomy_label", error, frame_index=frame_id, track_id=track_id))
    return report
