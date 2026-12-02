"""Reproducible, fixture-safe benchmark orchestration."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

from football_tracking.benchmarking.metrics_core import (
    evaluate_detections,
    evaluate_latency_resources,
    evaluate_tracking_and_identity,
    evaluate_semantics,
    expected_calibration_error,
)
from football_tracking.data.benchmark_dataset import DatasetManifest, check_dataset_readiness, validate_dataset_manifest
from football_tracking.data.taxonomy import VehicleTaxonomy

REPORT_VERSION = "benchmark_report.v1"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _canonical_digest(payload: dict[str, Any]) -> str:
    stable = dict(payload)
    stable.pop("generated_at", None)
    return hashlib.sha256(json.dumps(stable, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def run_benchmark(config_path: str | Path, output_dir: str | Path, *, overwrite: bool = False) -> dict[str, Any]:
    config_file = Path(config_path).resolve()
    raw = json.loads(config_file.read_text(encoding="utf-8")) if config_file.suffix == ".json" else _yaml(config_file)
    manifest_file = (config_file.parent / raw["manifest"]).resolve()
    manifest = DatasetManifest.load(manifest_file)
    taxonomy_value = raw.get("taxonomy")
    taxonomy_file = (config_file.parent / taxonomy_value).resolve() if taxonomy_value else Path(__file__).resolve().parents[2] / "configs" / "ontology" / "vehicle_taxonomy.v1.yaml"
    taxonomy = VehicleTaxonomy.load(taxonomy_file)
    validation = validate_dataset_manifest(manifest, taxonomy)
    readiness = check_dataset_readiness(manifest, manifest_dir=manifest_file.parent, require_sources=raw.get("mode") == "dataset")
    output = Path(output_dir).resolve()
    json_path, md_path = output / "benchmark_report.json", output / "benchmark_report.md"
    if not overwrite and (json_path.exists() or md_path.exists()):
        raise ValueError("benchmark output exists; pass overwrite=true")
    metrics: dict[str, Any] | None = None
    fixture = raw.get("predictions")
    if readiness["status"] == "READY" or raw.get("mode") == "fixture":
        if fixture:
            pred_path = (config_file.parent / fixture).resolve()
            predictions = json.loads(pred_path.read_text(encoding="utf-8"))
            metrics = {
                "detection": evaluate_detections(predictions.get("ground_truth", []), predictions.get("detections", [])),
                "tracking_identity": evaluate_tracking_and_identity(predictions.get("tracking_ground_truth", []), predictions.get("tracks", [])),
                "semantic": evaluate_semantics(predictions.get("semantic_ground_truth", []), predictions.get("semantics", [])),
                "calibration": expected_calibration_error(predictions.get("calibration", [])),
                "latency_resources": evaluate_latency_resources(predictions.get("runtime_metrics")),
            }
        else:
            readiness = {**readiness, "status": "DATA_REQUIRED"}
    verdict = "FAIL" if validation.has_errors else readiness["status"] if readiness["status"] == "DATA_REQUIRED" else "PASS"
    report: dict[str, Any] = {
        "report_schema_version": REPORT_VERSION,
        "verdict": verdict,
        "synthetic_fixture_warning": raw.get("mode") == "fixture",
        "provenance": {
            "git_commit": _git_commit(), "config_sha256": _sha256(config_file),
            "dataset_id": manifest.dataset_id, "dataset_version": manifest.dataset_version,
            "taxonomy_version": taxonomy.taxonomy_version, "taxonomy_sha256": taxonomy.source_sha256,
            "python_version": sys.version.split()[0],
        },
        "readiness": readiness,
        "validation": validation.to_dict(),
        "metrics": metrics,
    }
    report["deterministic_digest"] = _canonical_digest(report)
    output.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    md_path.write_text(_markdown(report), encoding="utf-8")
    return {"status": verdict, "report": str(json_path), "markdown": str(md_path), "deterministic_digest": report["deterministic_digest"]}


def _yaml(path: Path) -> dict[str, Any]:
    import yaml
    value = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(value, dict):
        raise ValueError("benchmark config root must be a mapping")
    return value


def _markdown(report: dict[str, Any]) -> str:
    lines = ["# Benchmark Report", "", f"- Verdict: **{report['verdict']}**", f"- Deterministic digest: `{report['deterministic_digest']}`", "", "## Provenance", "", "```json", json.dumps(report["provenance"], indent=2, sort_keys=True), "```", "", "## Readiness", "", "```json", json.dumps(report["readiness"], indent=2, sort_keys=True), "```", ""]
    if report.get("synthetic_fixture_warning"):
        lines.extend(["> SYNTHETIC FIXTURE VERIFICATION — NOT REAL-WORLD ACCURACY.", ""])
    return "\n".join(lines)
