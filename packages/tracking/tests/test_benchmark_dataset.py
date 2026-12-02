from __future__ import annotations

import json
from pathlib import Path

import pytest

from football_tracking.data.benchmark_dataset import (
    ANNOTATION_SCHEMA_VERSION,
    BenchmarkDatasetError,
    DatasetManifest,
    check_dataset_readiness,
    validate_annotation_payload,
    validate_dataset_manifest,
)
from football_tracking.data.taxonomy import VehicleTaxonomy


ROOT = Path(__file__).parents[1]
TAXONOMY = VehicleTaxonomy.load(ROOT / "configs/ontology/vehicle_taxonomy.v1.yaml")


def _manifest(tmp_path: Path) -> DatasetManifest:
    rows = []
    splits = {}
    for index, split in enumerate(("train", "val", "test"), 1):
        sequence_id = f"s{index}"
        splits[split] = [sequence_id]
        rows.append({
            "sequence_id": sequence_id,
            "split": split,
            "video_id": f"v{index}",
            "camera_id": f"c{index}",
            "session_id": f"session{index}",
            "source_reference": f"missing{index}.mp4",
            "frame_count": 2,
            "fps": 30,
            "image_width": 64,
            "image_height": 48,
            "annotation_path": f"a{index}.json",
            "annotation_version": ANNOTATION_SCHEMA_VERSION,
            "annotation_status": "verified",
        })
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps({
        "schema_version": "dataset_manifest.v1",
        "dataset_id": "fixture",
        "dataset_version": "1",
        "taxonomy_version": TAXONOMY.taxonomy_version,
        "license": "internal",
        "provenance": {"source": "synthetic"},
        "splits": splits,
        "sequences": rows,
    }), encoding="utf-8")
    return DatasetManifest.load(path)


def test_manifest_validates_split_disjointness_and_missing_data(tmp_path: Path) -> None:
    loaded = _manifest(tmp_path)
    assert not validate_dataset_manifest(loaded, TAXONOMY).has_errors
    readiness = check_dataset_readiness(loaded, manifest_dir=tmp_path)
    assert readiness["status"] == "DATA_REQUIRED"


def test_duplicate_video_is_split_leakage(tmp_path: Path) -> None:
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps({
        "schema_version": "dataset_manifest.v1", "dataset_id": "fixture", "dataset_version": "1",
        "taxonomy_version": TAXONOMY.taxonomy_version, "license": "internal", "provenance": {},
        "splits": {"train": ["s1"], "val": ["s2"], "test": []},
        "sequences": [
            {"sequence_id": "s1", "split": "train", "video_id": "same", "camera_id": "c1", "session_id": "a", "source_reference": "a", "frame_count": 1, "fps": 1, "image_width": 1, "image_height": 1, "annotation_path": "a", "annotation_version": "v1", "annotation_status": "verified"},
            {"sequence_id": "s2", "split": "val", "video_id": "same", "camera_id": "c2", "session_id": "b", "source_reference": "b", "frame_count": 1, "fps": 1, "image_width": 1, "image_height": 1, "annotation_path": "b", "annotation_version": "v1", "annotation_status": "verified"},
        ],
    }), encoding="utf-8")
    report = validate_dataset_manifest(DatasetManifest.load(path), TAXONOMY)
    assert any(issue.code == "split_leakage" for issue in report.issues)


def test_annotation_rejects_bad_taxonomy_and_duplicate_box() -> None:
    payload = {
        "schema_version": ANNOTATION_SCHEMA_VERSION,
        "sequence_id": "s1",
        "taxonomy_version": TAXONOMY.taxonomy_version,
        "frames": [{"frame_id": 1, "boxes": [
            {"ground_truth_track_id": "1", "bbox_xyxy": [0, 0, 10, 10], "parent_class": "car", "subtype": "box truck", "primary_color": "red"},
            {"ground_truth_track_id": "1", "bbox_xyxy": [0, 0, 10, 10], "parent_class": "car", "subtype": "box truck", "primary_color": "red"},
        ]}],
    }
    report = validate_annotation_payload(payload, TAXONOMY)
    codes = {issue.code for issue in report.issues}
    assert {"duplicate_box", "taxonomy_label"}.issubset(codes)


def test_manifest_requires_version(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text("{}", encoding="utf-8")
    with pytest.raises(BenchmarkDatasetError, match="schema_version"):
        DatasetManifest.load(path)
