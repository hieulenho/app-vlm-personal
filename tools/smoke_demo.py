"""Honest local-demo preflight; never substitutes mock metrics for live evidence."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any


def preflight(*, compose_file: str | Path = "deploy/docker-compose.local.yml") -> dict[str, Any]:
    docker = shutil.which("docker")
    if docker is None:
        return {"status": "DOCKER_REQUIRED", "reason": "Docker CLI is not installed or not on PATH", "metrics": {}}
    try:
        completed = subprocess.run([docker, "info"], capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "DOCKER_REQUIRED", "reason": f"Docker daemon unavailable: {type(exc).__name__}", "metrics": {}}
    if completed.returncode != 0:
        return {"status": "DOCKER_REQUIRED", "reason": "Docker daemon is unavailable", "metrics": {}}
    if not Path(compose_file).is_file():
        return {"status": "FAIL", "reason": f"Compose file missing: {compose_file}", "metrics": {}}
    return {
        "status": "READY_FOR_LIVE_CHECK",
        "reason": "Docker daemon is available; run the local stack and collect real telemetry",
        "metrics": {},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compose-file", default="deploy/docker-compose.local.yml")
    args = parser.parse_args()
    result = preflight(compose_file=args.compose_file)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "READY_FOR_LIVE_CHECK" else 3


if __name__ == "__main__":
    raise SystemExit(main())
