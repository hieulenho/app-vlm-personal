"""Resource benchmark contract that never fabricates hardware telemetry."""

from __future__ import annotations

import argparse
import json
import platform
import shutil
import sys
from pathlib import Path
from typing import Any

PROFILES = ("cpu", "rtx8gb", "cuda", "jetson")


def hardware_snapshot() -> dict[str, Any]:
    """Return available host facts; absent GPU telemetry remains null."""

    nvidia = shutil.which("nvidia-smi")
    return {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor() or None,
        "nvidia_smi": nvidia is not None,
    }


def benchmark_readiness(
    report: dict[str, Any] | None = None,
    *,
    target_profile: str | None = None,
    target_hardware: str | None = None,
) -> dict[str, Any]:
    """Validate a real telemetry report, returning HARDWARE_REQUIRED when absent."""

    result: dict[str, Any] = {
        "schema_version": "resource_benchmark.v1",
        "status": "HARDWARE_REQUIRED",
        "target_profile": target_profile,
        "target_hardware": target_hardware,
        "metrics": {},
        "required_metrics": [
            "p50_latency_ms", "p95_latency_ms", "frame_age_ms", "queue_age_ms",
            "time_to_label_ms", "processing_fps", "vram_mb", "ram_mb", "cpu_percent",
            "oom_count", "concurrency", "soak_seconds", "restart_recovery_seconds",
        ],
        "host": hardware_snapshot(),
    }
    if target_profile not in PROFILES or not target_hardware or not isinstance(report, dict):
        return result
    metrics = report.get("metrics")
    if not isinstance(metrics, dict) or any(metrics.get(key) is None for key in result["required_metrics"]):
        return result
    result["metrics"] = metrics
    result["status"] = "PASS"
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--profile", choices=PROFILES)
    parser.add_argument("--hardware")
    args = parser.parse_args(argv)
    report = json.loads(args.report.read_text(encoding="utf-8")) if args.report else None
    result = benchmark_readiness(report, target_profile=args.profile, target_hardware=args.hardware)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "PASS" else 3


if __name__ == "__main__":
    sys.exit(main())
