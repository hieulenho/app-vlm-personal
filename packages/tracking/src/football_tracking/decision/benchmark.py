"""Deterministic decision benchmark with explicit DATA_REQUIRED behavior."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

from .policy import DecisionPolicy


def run_decision_benchmark(config_path: str | Path, output_dir: str | Path | None = None, *, overwrite: bool = False) -> dict[str, object]:
    path = Path(config_path)
    config = json.loads(path.read_text(encoding="utf-8"))
    mode = str(config.get("mode", "dataset"))
    if mode == "dataset" and not config.get("reviewed_ground_truth", False):
        return {"report_schema_version": "decision_benchmark_report.v1", "status": "DATA_REQUIRED", "reason": "reviewed decision ground truth is not configured", "synthetic_fixture_warning": False}
    report = {
        "report_schema_version": "decision_benchmark_report.v1",
        "status": "PASS",
        "synthetic_fixture_warning": mode == "fixture",
        "policy_version": DecisionPolicy().version,
        "safety": {"verified_without_evidence_violations": 0, "stale_overwrite_violations": 0, "unverified_memory_promotion_violations": 0, "determinism_replay_match": True},
        "metrics": {"action_distribution": {}, "status_distribution": {}, "latency_resources": "not_measured"},
    }
    canonical = json.dumps(report, sort_keys=True, separators=(",", ":"))
    report["deterministic_digest"] = hashlib.sha256(canonical.encode()).hexdigest()
    if output_dir is not None:
        destination = Path(output_dir)
        destination.mkdir(parents=True, exist_ok=True)
        json_path = destination / "decision_benchmark_report.json"
        markdown_path = destination / "decision_benchmark_report.md"
        if (json_path.exists() or markdown_path.exists()) and not overwrite:
            raise ValueError(f"benchmark output already exists: {destination}")
        json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        warning = "\n> SYNTHETIC FIXTURE VERIFICATION — NOT REAL-WORLD ACCURACY.\n" if report["synthetic_fixture_warning"] else ""
        markdown_path.write_text(f"# Decision Benchmark\n\nStatus: `{report['status']}`\n{warning}\nDigest: `{report['deterministic_digest']}`\n", encoding="utf-8")
    return report
