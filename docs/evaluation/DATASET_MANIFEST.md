# Dataset Manifest

The reproducible evaluation manifest is `dataset_manifest.v1`. It describes dataset/version, taxonomy version, license, provenance, and one record per sequence. Each sequence records video/camera/session identity, source reference and optional SHA-256 hashes, frame count, FPS, dimensions, annotation version/status, and split.

Splits are `train`, `val`, and `test`. They are assigned at sequence/video/camera/session level, never by randomly sampling frames. The validator rejects overlap on the configured split-policy keys and reports missing real source files as `DATA_REQUIRED` rather than inventing scores.

Small synthetic manifests are committed under `packages/tracking/tests/fixtures/phase3_benchmark/`. Real media and annotations must remain outside Git or in an approved dataset store.
