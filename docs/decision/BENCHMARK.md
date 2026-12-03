# Decision Benchmark

Phase 7 benchmark fixtures exercise rule baseline, evidence-only, semantic-only, verified retrieval, ambiguous retrieval, and degraded provider/resource paths. Fixture results are deterministic plumbing verification and carry a synthetic warning; they are not production accuracy.

A dataset-mode run requires a reviewed decision ground-truth manifest and held-out calibration data. Without them, it returns `DATA_REQUIRED` with exit code `3`. Missing latency/resource telemetry is `not_measured`, never a fabricated zero.
