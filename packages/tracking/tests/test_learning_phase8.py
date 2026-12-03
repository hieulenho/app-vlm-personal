from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from football_tracking.learning import (
    ArtifactStage,
    DatasetSnapshot,
    DryRunTrainingBackend,
    FileModelRegistry,
    LearningSample,
    ModelArtifact,
    VerificationStatus,
    build_snapshot,
    curate_samples,
)
from football_tracking.learning.benchmark import run_learning_benchmark
from football_tracking.learning.promotion import check_promotion_gate


class LearningPhase8Tests(unittest.TestCase):
    def sample(self, sample_id: str, *, status=VerificationStatus.VERIFIED, content_hash="hash-1", video_id="video-1"):
        return LearningSample(sample_id, f"obs-{sample_id}", "session-1", "session-1:t1", 1, "source", "camera-1", video_id, ("e1",), content_hash, "car", verification_status=status, reviewer="reviewer", reviewed_at="2026-01-01T00:00:00+00:00")

    def snapshot(self, output: str):
        snapshot, report = build_snapshot([self.sample("s1")], dataset_id="traffic", dataset_version="1", creation_commit="commit", output_dir=output, assignments={"s1": "train"})
        self.assertIsNotNone(snapshot)
        return snapshot

    def test_unverified_is_excluded(self):
        report = curate_samples([self.sample("candidate", status=VerificationStatus.UNVERIFIED)])
        self.assertFalse(report.accepted)
        self.assertEqual("unverified", report.rejected[0].reason)

    def test_snapshot_is_deterministic_and_reports(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            left = self.snapshot(first)
            right = self.snapshot(second)
            self.assertEqual(left.manifest_hash, right.manifest_hash)
            self.assertTrue((Path(first) / "quality_report.json").exists())
            self.assertTrue((Path(first) / "leakage_report.json").exists())

    def test_leakage_fails_snapshot(self):
        with tempfile.TemporaryDirectory() as output:
            snapshot, report = build_snapshot([self.sample("s1"), self.sample("s2", content_hash="hash-2")], dataset_id="traffic", dataset_version="1", creation_commit="commit", output_dir=output, assignments={"s1": "train", "s2": "test"})
            self.assertIsNone(snapshot)
            self.assertGreater(report.leakage_count, 0)

    def test_training_backend_is_dry_run(self):
        with tempfile.TemporaryDirectory() as output:
            snapshot = self.snapshot(output)
            run = DryRunTrainingBackend().train(snapshot, {"random_seed": 42, "base_model_id": "pending"})
            self.assertEqual("dry_run", run.status)

    def test_registry_requires_approval_and_rollback(self):
        with tempfile.TemporaryDirectory() as directory:
            registry = FileModelRegistry(Path(directory) / "registry.json")
            artifact = ModelArtifact("m1", "1", "hash", "private://artifact", "fixture", "mock", "classification", "traffic.vehicle.v1", "compact.v1", "snapshot", "run", "approved", {}, {})
            registry.register(artifact)
            with self.assertRaises(ValueError):
                registry.transition("m1", ArtifactStage.PRODUCTION, actor="reviewer", reason="promote", benchmark_evidence=("eval",), rollback_target=None)
            gate = check_promotion_gate(artifact, {"status": "PASS"}, rollback_target=None, explicit_approval=True)
            self.assertFalse(gate.passed)

    def test_real_learning_benchmark_requires_data(self):
        config = Path(__file__).parent / "fixtures" / "phase8_learning" / "learning_benchmark_real_template.json"
        self.assertEqual("DATA_REQUIRED", run_learning_benchmark(config)["status"])


if __name__ == "__main__":
    unittest.main()
