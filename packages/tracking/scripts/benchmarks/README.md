# Benchmark Tools

Builders for detector, tracker, IDSW, semantic, runtime, and final reports. Their inputs are
versioned contracts under `configs/benchmarks/`; generated results belong under
`outputs/benchmarks/`.

## Paired detailed traffic labels

`build_traffic_label_comparison.py` is an artifact-only scorer for comparing two or more recorded
VLM outputs (for example, 2B and 4B) against the same reviewed civilian-traffic ground truth. It
never starts a model or calls a live endpoint. Each manifest sample must provide `ground_truth`
with `source_kind: human_reviewed` (or `official`), a `review.status: reviewed` provenance block,
`tracks`, and a 64-character `evidence_sha256`. Every prediction artifact must carry that exact
same evidence digest. Prediction artifacts use `tracks` (or `results`) with `track_id`,
`class_label`, `fine_label`, and `color`; optional `latencies_ms` records milliseconds.

Example:

```powershell
python packages/tracking/scripts/benchmarks/build_traffic_label_comparison.py `
  --manifest configs/benchmarks/traffic_label_comparison.yaml `
  --output-dir outputs/benchmarks/traffic-labels --overwrite
```

The JSON/CSV/Markdown outputs include parent, fine, and color accuracy, coverage,
selective accuracy, p50/p95 latency, paired deltas against the first model, artifact hashes, and
an explicit `measurement_status`. Missing or mismatched evidence yields `DATA_REQUIRED` and
`NOT_A_MEASUREMENT`; it must not be reported as a model result. Keep confidential or restricted
traffic data out of committed artifacts. The test suite includes a successful paired fixture and an
evidence-mismatch guard:

```powershell
python -m pytest packages/tracking/tests/test_traffic_label_comparison.py -q
```
