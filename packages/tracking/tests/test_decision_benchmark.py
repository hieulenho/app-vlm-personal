from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from football_tracking.decision.benchmark import run_decision_benchmark


class DecisionBenchmarkTests(unittest.TestCase):
    def test_fixture_is_reproducible_and_writes_reports(self):
        config = Path(__file__).parent / "fixtures" / "phase7_decision" / "decision_benchmark_config.fixture.json"
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            left = run_decision_benchmark(config, first)
            right = run_decision_benchmark(config, second)
            self.assertEqual("PASS", left["status"])
            self.assertTrue(left["synthetic_fixture_warning"])
            self.assertEqual(left["deterministic_digest"], right["deterministic_digest"])
            self.assertTrue((Path(first) / "decision_benchmark_report.json").is_file())
            self.assertTrue((Path(first) / "decision_benchmark_report.md").is_file())

    def test_real_template_requires_data(self):
        config = Path(__file__).parent / "fixtures" / "phase7_decision" / "decision_benchmark_config.real_template.json"
        result = run_decision_benchmark(config)
        self.assertEqual("DATA_REQUIRED", result["status"])
        self.assertFalse(result["synthetic_fixture_warning"])

    def test_output_overwrite_is_explicit(self):
        config = Path(__file__).parent / "fixtures" / "phase7_decision" / "decision_benchmark_config.fixture.json"
        with tempfile.TemporaryDirectory() as output:
            run_decision_benchmark(config, output)
            with self.assertRaises(ValueError):
                run_decision_benchmark(config, output)


if __name__ == "__main__":
    unittest.main()
