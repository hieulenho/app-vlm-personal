from __future__ import annotations

import json
from pathlib import Path

from football_tracking.benchmarking.harness import run_benchmark


FIXTURE = Path(__file__).parent / "fixtures" / "phase3_benchmark"


def test_fixture_report_is_reproducible(tmp_path: Path) -> None:
    config = FIXTURE / "benchmark_config.fixture.json"
    first = run_benchmark(config, tmp_path / "one")
    second = run_benchmark(config, tmp_path / "two")
    assert first["status"] == "PASS"
    assert first["deterministic_digest"] == second["deterministic_digest"]
    assert json.loads(Path(first["report"]).read_text())["synthetic_fixture_warning"] is True
    assert Path(first["markdown"]).is_file()


def test_real_manifest_reports_data_required(tmp_path: Path) -> None:
    config = tmp_path / "real.json"
    config.write_text(json.dumps({
        "mode": "dataset",
        "manifest": str(FIXTURE / "dataset_manifest.real_template.json"),
        "taxonomy": str(FIXTURE.parents[2] / "configs" / "ontology" / "vehicle_taxonomy.v1.yaml"),
    }), encoding="utf-8")
    result = run_benchmark(config, tmp_path / "real-report")
    assert result["status"] == "DATA_REQUIRED"
