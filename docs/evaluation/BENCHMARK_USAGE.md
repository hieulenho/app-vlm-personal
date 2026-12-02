# Benchmark Usage

From the repository root, install the tracking package and run the deterministic fixture:

```powershell
$env:PYTHONPATH = "$PWD/packages/tracking/src"
python -m football_tracking.cli validate-dataset `
  --manifest packages/tracking/tests/fixtures/phase3_benchmark/dataset_manifest.fixture.json
python -m football_tracking.cli run-benchmark `
  --config packages/tracking/tests/fixtures/phase3_benchmark/benchmark_config.fixture.json `
  --output-dir packages/tracking/outputs/phase3-fixture
```

The runner writes `benchmark_report.json` and `benchmark_report.md`, records Git/config/dataset/taxonomy provenance and a deterministic digest, and labels fixture output as synthetic verification rather than real-world accuracy. Run it twice in separate output directories and compare `deterministic_digest`.

The real template intentionally returns exit code `3` and `DATA_REQUIRED` until reviewed media, annotations and predictions are provisioned. Exit code `1` means invalid input or a failed validation gate; exit code `2` means CLI/IO error.
