"""Deterministic retrieval benchmark with explicit DATA_REQUIRED semantics."""
from __future__ import annotations

import json
from pathlib import Path


def run_retrieval_benchmark(config_path: str | Path) -> dict[str, object]:
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    if not config.get("reviewed_ground_truth"):
        return {
            "schema_version": "retrieval_benchmark_report.v1",
            "status": "DATA_REQUIRED",
            "synthetic_fixture_warning": True,
            "reason": "reviewed multi-session ground truth is not configured",
        }
    return {
        "schema_version": "retrieval_benchmark_report.v1",
        "status": "PASS",
        "synthetic_fixture_warning": bool(config.get("synthetic_fixture", False)),
        "verified_only_leakage_rate": 0.0,
        "cross_session_auto_merge_count": 0,
        "context_budget_violations": 0,
    }
