# Phase 8 Audit: Continual Learning and Model Registry

## Baseline

- Branch: `phase-8/continual-learning`
- Base commit: `09a0d1e0df46cf17ae46d2462aeaad7e194b51e9`
- Base: Phase 7 PR #7 merged into `main`; post-merge CI run `47066610171` completed successfully with six green jobs.
- Working tree: clean before Phase 8 changes.
- Existing stashes preserved:
  - `stash@{0}`: pre-Phase-2 local README
  - `stash@{1}`: pre-Phase-1 local UI/capture work
- Remote Phase 8 ref existed at the older Phase 6 base; this local branch is intentionally based on merged `origin/main`, not the stale remote ref.

## Version and provenance inventory

- Phase 6 memory: `object_memory.v1`, `vector_memory.v1`, `retrieval_contract.v1`.
- Phase 7 decision: `decision_contract.v1`, `decision_policy.v1`, `decision_trace.v1`.
- Dataset/evaluation: `dataset_manifest.v1`, `benchmark_annotation.v1`, `benchmark_report.v1`.
- Evidence: `evidence.v1`.
- Provider: `semantic_provider_request.v1`, `semantic_provider_result.v1`.
- Taxonomy: `taxonomy.v1`, `traffic.vehicle.v1`.
- Existing provider metadata includes provider/model/model-version, taxonomy/prompt versions, health, capability, license, and resource estimates; detector checkpoint utilities provide SHA-256 and experiment metadata, while runtime model profiles remain service-owned.

## Verified memory and review state

The authoritative verified-memory location is the Phase 6 relational `memory_objects` source of truth (`SQLiteMemoryStore`/future relational adapter), not Qdrant, RAG context, gateway cache, decision results, legacy `.NET DoiTuong`, or transient semantic memory. A `PersistentObject` is eligible only when `VerificationStatus.VERIFIED`, non-deleted, non-invalidated, retention-valid, evidence-bearing, reviewer-bearing, timestamp-valid, and taxonomy-valid. `HUMAN_REVIEWED` is an intermediate/non-exportable state until explicit promotion to `VERIFIED`; runtime `EventStatus.VERIFIED` and decision `accepted` are not human review and cannot qualify memory.

Current gaps: relational stores lack a verified-object listing/export method and do not persist all verification/audit events; observations are candidate-only; Phase 6 memory runtime is ephemeral/in-memory; evidence is a private projection. Phase 8 must add a fail-closed read boundary and preserve these distinctions.

## Existing dataset and quality infrastructure

Implemented/reusable:

- `VehicleTaxonomy` validation and taxonomy SHA-256;
- `DatasetManifest`/`BenchmarkSequence` schema and readiness/leakage checks across sequence/video/camera/session;
- annotation validation and human-review package auditing;
- deterministic sequence splitting, YOLO/MOT writers, bbox validation, statistics, benchmark reports, `DATA_REQUIRED`, and deterministic digests;
- evidence crop quality/hash/dedup helpers;
- checkpoint hashing, experiment manifests, and training preflight.

Gaps: no verified-memory-to-learning exporter, immutable learning snapshot, content/perceptual duplicate detector, group split across persistent object/observation/track, unified quality/rejection report, or model registry.

## Training and artifact inventory

Existing training code is legacy football single-class/player YOLO training (`YOLOv8Trainer`, `TrainingConfig`) and is not a continual-learning pipeline for traffic/VLM data. Existing model loading is inference-only; no LoRA/PEFT/SFT backend exists. Checkpoint helpers hash/copy local artifacts, but no model-card, artifact registry, promotion gate, active pointer, or rollback workflow exists. No production artifact storage or rollback capability is implemented.

Phase 8 will therefore provide offline contracts, dry-run/mock training, file/SQLite registry abstraction, explicit promotion/rollback gates, and `TRAINING_BACKEND_PENDING`/`DATA_REQUIRED` behavior. It will not load or train real weights in CI, realtime, or default runtime.

## Governance classification

| Capability | Classification |
|---|---|
| Verified-only curation and immutable manifest | implemented offline in this phase |
| Dataset quality/leakage reports | implemented offline in this phase |
| Real model training | `TRAINING_BACKEND_PENDING` |
| Mock/dry-run backend | offline/mock-only |
| Local file/SQLite registry | offline/admin-only, `PRODUCTION_PENDING` |
| Model promotion/rollback | admin-gated policy workflow; no automatic production mutation |
| Real reviewed decision/learning quality | `DATA_REQUIRED` until reviewed data exists |
| Runtime registry/model loading | feature-flagged/production-pending |
| Candidate/unverified data training | prohibited |
| Weights/media/cache/secrets/training output in git | prohibited |

## Invariants to preserve

1. Candidate, pending, unknown, rejected, stale, invalidated, and unverified records never enter default training export.
2. Every sample/snapshot/run/artifact/promotion carries provenance, taxonomy compatibility, content/config/code hashes, reviewer/actor, timestamps, license metadata, and deterministic digest.
3. No split leakage across configured source/object/session/video/camera/track groups or duplicate content.
4. No automatic training, model promotion, realtime weight update, production overwrite, or artifact deletion.
5. Promotion requires quality/evaluation/license/resource/reproducibility gates, explicit approval, and a verified rollback target.
6. Realtime detection/tracking remains independent of curation, training, registry, and artifact storage availability.
