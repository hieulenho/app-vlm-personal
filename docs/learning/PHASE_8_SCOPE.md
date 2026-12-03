# Phase 8 Scope

## Implemented offline

- Versioned learning/sample/snapshot/training/artifact/promotion/model-card/data-card contracts.
- Verified-only curation boundary, deterministic rejection/leakage checks, immutable snapshot reports.
- Dry-run training backend contract and offline file registry stage/rollback boundary.
- Promotion safety gate and benchmark status semantics.

## Pending/degraded

- Real reviewed learning data: `DATA_REQUIRED`.
- Real training backend: `TRAINING_BACKEND_PENDING`.
- Production registry/artifact store: `PRODUCTION_PENDING`.
- Real evaluation and production promotion: human/admin gated and unavailable without reviewed evidence.

## Out of scope

No automatic training, automatic promotion, realtime weight update, continual-learning loop in production, model deletion, vehicle control, candidate/unverified training, synthetic production claims, or committed weights/media/cache/secrets/database/vector/runtime artifacts.
