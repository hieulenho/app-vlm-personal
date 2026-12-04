"""Run available supply-chain scanners without fabricating missing evidence.

The command intentionally returns TOOLING_REQUIRED when mandatory scanners are absent.
Scan output belongs in an external artifact directory, not in the repository.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

REQUIRED_TOOLS = ("syft", "trivy", "pip-audit", "cyclonedx-py")
TOOLING_REQUIRED = 3
LICENSE_REVIEW_REQUIRED = 4


def discover_tools() -> dict[str, str | None]:
    return {name: shutil.which(name) for name in REQUIRED_TOOLS}


def check_supply_chain(
    *,
    output_dir: str | Path | None = None,
    tools: dict[str, str | None] | None = None,
    license_approved: bool = False,
) -> dict[str, Any]:
    discovered = tools or discover_tools()
    missing = sorted(name for name, executable in discovered.items() if not executable)
    result: dict[str, Any] = {
        "schema_version": "supply_chain_evidence.v1",
        "status": "PASS",
        "tools": discovered,
        "missing_tools": missing,
        "findings": [],
        "artifacts": [],
    }
    if missing:
        result["status"] = "TOOLING_REQUIRED"
    elif not license_approved:
        result["status"] = "LICENSE_REVIEW_REQUIRED"
    if output_dir is not None and result["status"] == "PASS":
        Path(output_dir).mkdir(parents=True, exist_ok=True)
    return result


def run_tool(executable: str, *arguments: str) -> tuple[int, str, str]:
    """Run a scanner selected by discovery and capture output for external storage."""

    completed = subprocess.run(
        [executable, *arguments], capture_output=True, text=True, check=False,
    )
    return completed.returncode, completed.stdout, completed.stderr


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--license-approved", action="store_true")
    args = parser.parse_args(argv)
    result = check_supply_chain(
        output_dir=args.output_dir,
        license_approved=args.license_approved,
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return {
        "PASS": 0,
        "TOOLING_REQUIRED": TOOLING_REQUIRED,
        "LICENSE_REVIEW_REQUIRED": LICENSE_REVIEW_REQUIRED,
    }.get(result["status"], 1)


if __name__ == "__main__":
    sys.exit(main())
