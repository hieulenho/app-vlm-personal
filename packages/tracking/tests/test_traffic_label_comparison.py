from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml

from football_tracking.benchmarking.traffic_label_comparison import (
    build_traffic_label_comparison,
)


def _digest() -> str:
    return hashlib.sha256(b"reviewed civilian traffic evidence").hexdigest()


def _write_manifest(tmp_path: Path, *, matching: bool = True) -> Path:
    digest = _digest()
    gt = {
        "source": "reviewed civilian traffic sample",
        "source_kind": "human_reviewed",
        "review": {"status": "reviewed", "annotator": "reviewer-1", "reviewed_at": "2026-12-20", "method": "double-check", "source": "civilian clip"},
        "evidence_sha256": digest,
        "tracks": [{"track_id": 1, "class_label": "car", "fine_label": "sedan", "color": "red"}],
    }
    def artifact(label: str, latency: float) -> dict:
        return {"evidence_sha256": digest if matching else _digest().replace("a", "b"), "tracks": [{"track_id": 1, "class_label": label, "fine_label": "sedan", "color": "red"}], "latencies_ms": [latency]}
    paths = []
    for name, label, latency in (("small", "car", 20), ("large", "truck", 30)):
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(artifact(label, latency)), encoding="utf-8")
        paths.append(path)
    manifest = tmp_path / "manifest.yaml"
    manifest.write_text(yaml.safe_dump({"scope": "civilian traffic", "models": [{"id": "small", "prediction": str(paths[0])}, {"id": "large", "prediction": str(paths[1])}], "samples": [{"sample_id": "clip-1", "ground_truth": gt}]}), encoding="utf-8")
    return manifest


def test_paired_report_scores_dimensions_and_latency(tmp_path: Path) -> None:
    result = build_traffic_label_comparison(_write_manifest(tmp_path), tmp_path / "out")
    assert result["status"] == "ok"
    assert result["measurement_status"] == "REAL_REVIEWED_GT"
    assert result["models"][0]["dimensions"]["parent"]["accuracy"] == 1.0
    assert result["models"][1]["dimensions"]["parent"]["accuracy"] == 0.0
    assert result["models"][0]["latency_ms"]["p50"] == 20.0
    assert Path(result["paths"]["csv"]).is_file()


def test_evidence_mismatch_blocks_measurement_without_inventing_metrics(tmp_path: Path) -> None:
    result = build_traffic_label_comparison(_write_manifest(tmp_path, matching=False), tmp_path / "out")
    assert result["status"] == "DATA_REQUIRED"
    assert result["measurement_status"] == "NOT_A_MEASUREMENT"
    assert any("evidence_sha256" in issue for issue in result["missing_data"])
    assert result["models"][0]["dimensions"]["parent"]["accuracy"] is None
