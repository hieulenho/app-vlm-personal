"""Dataset-independent command line utilities for traffic tracking."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Traffic tracking utilities")
    commands = parser.add_subparsers(dest="command", required=True)
    doctor = commands.add_parser("doctor", help="Check the local runtime environment.")
    doctor.add_argument("--config", type=Path)
    doctor.add_argument("--json", action="store_true")
    validate = commands.add_parser("validate-dataset", help="Validate a versioned benchmark dataset manifest.")
    validate.add_argument("--manifest", type=Path, required=True)
    validate.add_argument("--taxonomy", type=Path)
    validate.add_argument("--require-media", action="store_true")
    validate.add_argument("--json", action="store_true")
    benchmark = commands.add_parser("run-benchmark", help="Run a deterministic benchmark report.")
    benchmark.add_argument("--config", type=Path, required=True)
    benchmark.add_argument("--output-dir", type=Path, required=True)
    benchmark.add_argument("--overwrite", action="store_true")
    retrieval = commands.add_parser("run-retrieval-benchmark", help="Run the deterministic memory retrieval benchmark.")
    retrieval.add_argument("--config", type=Path, required=True)
    migrate = commands.add_parser("memory-migrate", help="Apply object-memory SQLite migrations.")
    migrate.add_argument("--db", type=Path, required=True)
    decision_benchmark = commands.add_parser("run-decision-benchmark", help="Run the deterministic decision benchmark.")
    decision_benchmark.add_argument("--config", type=Path, required=True)
    decision_benchmark.add_argument("--output-dir", type=Path)
    decision_benchmark.add_argument("--overwrite", action="store_true")
    learning_benchmark = commands.add_parser("run-learning-benchmark", help="Run the offline learning benchmark.")
    learning_benchmark.add_argument("--config", type=Path, required=True)
    release_manifest = commands.add_parser(
        "validate-release-manifest", help="Validate immutable release evidence.",
    )
    release_manifest.add_argument("--manifest", type=Path, required=True)
    release_manifest.add_argument("--strict", action="store_true")
    release_manifest.add_argument("--expected-commit")
    for name, help_text in {
        "track-video": "Track a video using an explicit tracking config.",
        "cache-detections": "Create shared detections for tracker comparisons.",
        "compare-trackers": "Run trackers on a common detection cache.",
        "evaluate-tracking": "Evaluate cached MOT predictions with TrackEval.",
        "train-detector": "Fine-tune a detector on an explicitly configured dataset.",
        "evaluate-detector": "Evaluate a detector against annotated images.",
        "preflight-training": "Validate training configuration and dataset.",
    }.items():
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--config", type=Path, required=True)
        command.add_argument("--device")
        command.add_argument("--max-frames", type=int)
        command.add_argument("--max-sequences", type=int)
        command.add_argument("--overwrite", action="store_true", default=None)
        command.add_argument("--dry-run", action="store_true")
        if name == "track-video":
            command.add_argument("--source", type=Path)
            command.add_argument("--output-video", type=Path)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        if args.command == "validate-dataset":
            from football_tracking.data.benchmark_dataset import DatasetManifest, check_dataset_readiness, validate_dataset_manifest
            from football_tracking.data.taxonomy import VehicleTaxonomy
            taxonomy_path = args.taxonomy or Path(__file__).resolve().parents[2] / "configs" / "ontology" / "vehicle_taxonomy.v1.yaml"
            taxonomy = VehicleTaxonomy.load(taxonomy_path)
            manifest = DatasetManifest.load(args.manifest)
            validation = validate_dataset_manifest(manifest, taxonomy, require_sources=args.require_media)
            payload = {"status": "INVALID" if validation.has_errors else "READY", "validation": validation.to_dict()}
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 1 if validation.has_errors else 0
        if args.command == "run-benchmark":
            from football_tracking.benchmarking.harness import run_benchmark
            result = run_benchmark(args.config, args.output_dir, overwrite=args.overwrite)
            print(json.dumps(result, indent=2, sort_keys=True))
            return {"PASS": 0, "DATA_REQUIRED": 3, "FAIL": 1}.get(result["status"], 2)
        if args.command == "run-retrieval-benchmark":
            from football_tracking.memory.benchmark import run_retrieval_benchmark
            result = run_retrieval_benchmark(args.config)
            print(json.dumps(result, indent=2, sort_keys=True))
            return {"PASS": 0, "DATA_REQUIRED": 3, "FAIL": 1}.get(result["status"], 2)
        if args.command == "memory-migrate":
            import sqlite3
            from football_tracking.memory.migrator import MigrationRunner
            connection = sqlite3.connect(args.db)
            applied = MigrationRunner(connection).run()
            connection.close()
            print(json.dumps({"status": "PASS", "applied": applied}, indent=2, sort_keys=True))
            return 0
        if args.command == "run-decision-benchmark":
            from football_tracking.decision.benchmark import run_decision_benchmark
            result = run_decision_benchmark(args.config, args.output_dir, overwrite=args.overwrite)
            print(json.dumps(result, indent=2, sort_keys=True))
            return {"PASS": 0, "DATA_REQUIRED": 3, "FAIL": 1}.get(result["status"], 2)
        if args.command == "run-learning-benchmark":
            from football_tracking.learning.benchmark import run_learning_benchmark
            result = run_learning_benchmark(args.config)
            print(json.dumps(result, indent=2, sort_keys=True))
            return {"PASS": 0, "DATA_REQUIRED": 3, "TRAINING_BACKEND_PENDING": 3, "FAIL": 1}.get(result["status"], 2)
        if args.command == "validate-release-manifest":
            from football_tracking.release.manifest import load_manifest, validate_manifest

            result = validate_manifest(
                load_manifest(args.manifest),
                strict=args.strict,
                expected_commit=args.expected_commit,
            )
            print(json.dumps(result.to_dict(), indent=2, sort_keys=True))
            if result.status == "PASS":
                return 0
            if result.status == "PRODUCTION_PENDING":
                return 3
            return 1
        if args.command == "validate-dataset":
            from football_tracking.data.benchmark_dataset import DatasetManifest, validate_dataset_manifest
            from football_tracking.data.taxonomy import VehicleTaxonomy
            taxonomy_path = args.taxonomy or Path(__file__).resolve().parents[2] / "configs" / "ontology" / "vehicle_taxonomy.v1.yaml"
            taxonomy = VehicleTaxonomy.load(taxonomy_path)
            manifest = DatasetManifest.load(args.manifest)
            report = validate_dataset_manifest(manifest, taxonomy, require_sources=args.require_media)
            payload = {"status": "INVALID" if report.has_errors else "READY", "validation": report.to_dict()}
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 1 if report.has_errors else 0
        if args.command == "run-benchmark":
            from football_tracking.benchmarking.harness import run_benchmark
            result = run_benchmark(args.config, args.output_dir, overwrite=args.overwrite)
            print(json.dumps(result, indent=2, sort_keys=True))
            return {"PASS": 0, "DATA_REQUIRED": 3, "FAIL": 1}.get(result["status"], 2)
        if args.command == "doctor":
            from football_tracking.utils.environment import format_doctor_report, run_doctor

            report = run_doctor(config_path=args.config)
            output = (
                json.dumps(report.to_dict(), indent=2)
                if args.json else format_doctor_report(report)
            )
            print(output)
            return report.exit_code
        overrides = {
            key: value for key, value in vars(args).items()
            if key not in {"command", "config", "dry_run"} and value is not None
        }
        if args.command == "track-video":
            from football_tracking.tracking.pipeline import run_tracking

            result = run_tracking(args.config, overrides=overrides, dry_run=args.dry_run)
        elif args.command == "cache-detections":
            from football_tracking.detection.cache import create_detection_cache

            result = create_detection_cache(args.config, overrides=overrides, dry_run=args.dry_run)
        elif args.command in {"compare-trackers", "evaluate-tracking"}:
            from football_tracking.experiments.experiment_runner import (
                compare_trackers,
                evaluate_tracking_outputs,
            )

            runner = (
                compare_trackers
                if args.command == "compare-trackers" else evaluate_tracking_outputs
            )
            result = runner(args.config, overrides=overrides, dry_run=args.dry_run)
        elif args.command == "evaluate-detector":
            from football_tracking.detection.evaluate import evaluate_detector

            result = evaluate_detector(args.config, overrides=overrides, dry_run=args.dry_run)
        else:
            from football_tracking.detection.trainer import YOLOv8Trainer, run_training_preflight
            from football_tracking.detection.training_config import load_training_config

            config = load_training_config(args.config, overrides=overrides)
            if args.command == "preflight-training":
                report = run_training_preflight(config)
                print(json.dumps(report.to_dict(), indent=2, default=str))
                return int(report.has_errors)
            result = YOLOv8Trainer(config).train(dry_run=args.dry_run)
        print(json.dumps(result, indent=2, default=str))
        if result.get("status") in {"failed", "validation_failed"}:
            return 1
        if args.command == "track-video" and not args.dry_run:
            return int(bool(result["summary"]["validation"]["summary"]["errors"]))
        return 0
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
