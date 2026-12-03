# Compose Profiles and Topology

Phase 10 classification:

| Profile | Intended services | Status |
|---|---|---|
| `inference-only` | gateway + YOLO + tracker; semantic optional/degraded | supported by split base compose; no persistence dependency |
| `full-stack` | frontend/API plus explicitly configured persistence/evidence | production-pending; credentials and private stores required |
| `development` | local source builds and mock/local flags | source-build profile; never production |
| `benchmark` | deterministic mock/fixture services | test-only; no model downloads |
| `test` | CPU/mock services | CI/test-only |

The existing compose files remain compatibility entry points. Release operators should use immutable image variables and explicit model/cache mounts. Private workers must not be exposed directly; only the gateway/frontend boundary is published. Qwen/Memory degradation must not prevent detector/tracker startup.
