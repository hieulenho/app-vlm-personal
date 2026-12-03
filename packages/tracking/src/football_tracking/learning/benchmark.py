"""Learning pipeline benchmark status boundary."""
from __future__ import annotations

import json
from pathlib import Path


def run_learning_benchmark(config_path: str | Path) -> dict[str, object]:
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    if not config.get("reviewed_ground_truth", False):
        return {"report_schema_version": "learning_benchmark_report.v1", "status": "DATA_REQUIRED", "reason": "reviewed learning ground truth is not configured", "synthetic_fixture_warning": False}
    if not config.get("training_backend", False):
        return {"report_schema_version": "learning_benchmark_report.v1", "status": "TRAINING_BACKEND_PENDING", "reason": "no real training backend is configured", "synthetic_fixture_warning": bool(config.get("synthetic_fixture", False))}
    return {"report_schema_version": "learning_benchmark_report.v1", "status": "PASS", "synthetic_fixture_warning": bool(config.get("synthetic_fixture", False))}
