"""Build an artifact-only paired report for detailed traffic VLM labels."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from football_tracking.benchmarking.traffic_label_comparison import (
    TrafficLabelComparisonError,
    build_traffic_label_comparison,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True, help="Paired YAML manifest")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    try:
        result = build_traffic_label_comparison(args.manifest, args.output_dir, overwrite=args.overwrite)
    except (OSError, ValueError, TrafficLabelComparisonError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
