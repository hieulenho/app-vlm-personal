"""Truthful acceptance matrix reducer for RC1 readiness reporting."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

BLOCKING = {"FAIL", "BLOCKED", "PRODUCTION_PENDING", "DATA_REQUIRED", "HARDWARE_REQUIRED", "TOOLING_REQUIRED", "LICENSE_REVIEW_REQUIRED"}


def load_matrix(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("gates"), list):
        raise ValueError("acceptance matrix must contain a gates list")
    return payload


def reduce_matrix(matrix: dict[str, Any]) -> dict[str, Any]:
    gates = matrix["gates"]
    statuses = [str(gate.get("result", "FAIL")) for gate in gates if isinstance(gate, dict)]
    blocking = sorted({status for status in statuses if status in BLOCKING})
    engineering_ready = not any(status in {"FAIL", "BLOCKED"} for status in statuses)
    verdict = "READY_WITH_EXPLICIT_LIMITATIONS" if engineering_ready and not blocking else "BLOCKED"
    return {
        "schema_version": "rc1_readiness.v1",
        "verdict": verdict,
        "engineering_rc1_ready": engineering_ready,
        "blocking_statuses": blocking,
        "gate_count": len(gates),
        "tag_created": False,
        "production_release_created": False,
    }
