# Phase 9 Audit: API, UI, Review Workflow, and Observability

## Baseline

- Branch: `phase-9/api-ui-observability`
- Base: `0cec736bd59c6c5519e9ecd39a7de1b26246e438`
- Base source: Phase 8 PR #8 merged into `main`; post-merge CI run `47111337744` was green.
- Working tree: clean before Phase 9 changes.
- Existing stashes preserved:
  - `stash@{0}`: pre-Phase-2 local README
  - `stash@{1}`: pre-Phase-1 local UI/capture work

## Version inventory

- Wire: `vlm.split.v1`; core event contracts `vlm.contracts.v1`, `detection.v1`, `track.v1`, `semantic_evidence.v1`, `semantic_label.v1`, `decision.v1`.
- Phase 4: `evidence.v1`.
- Phase 5: `semantic_provider_request.v1`, `semantic_provider_result.v1`.
- Phase 6: `object_memory.v1`, `vector_memory.v1`, `retrieval_contract.v1`.
- Phase 7: `decision_contract.v1`, `decision_policy.v1`, `decision_trace.v1`.
- Phase 8: `learning_sample.v1`, `dataset_snapshot.v1`, `annotation_review.v1`, `training_run.v1`, `model_artifact.v1`, `model_promotion.v1`, `model_card.v1`, `data_card.v1`.
- Taxonomy: `taxonomy.v1` / `traffic.vehicle.v1`.
- Phase 9 adds `api_contract.v1`, `review_contract.v1`, `observability_contract.v1`, and `audit_contract.v1` additively.

## End-to-end paths

1. Browser capture in `apps/web/ObjectDetection/wwwroot/index.html` posts a multipart frame to `/api/v1/detect`; nginx proxies to FastAPI; `routes.py` calls `SplitVlmRealtimeEngine.process_frame`; gateway calls detector and tracker synchronously, then queues evidence/semantic/decision work; response is adapted through `compat_adapter.py` and delivered to Blazor `Home.razor`.
2. Semantic callbacks update gateway cache asynchronously, but Blazor currently parses mostly legacy fields and omits canonical/decision/evidence/provenance metadata. Gateway also has known gaps around `identity_diagnostics` and decision-field projection.
3. Manual `DoiTuong` save is a separate Blazor→ASP.NET multipart→MySQL/legacy MinIO catalog path. It must not verify Phase 6 memory or create Phase 8 learning data.
4. Phase 6 memory lifecycle, review, audit, and reconciliation are Python APIs only; no HTTP review surface exists. Memory runtime is opt-in/in-memory and gateway candidate writes are currently a stub.
5. Phase 7 decision runtime is opt-in and asynchronous; provider output remains candidate-only and retrieval is advisory verified-only.

## Current implementation classification

| Area | Status | Finding |
|---|---|---|
| Legacy inference wire/UI fields | implemented/compatibility | `vlm.split.v1`, track IDs, bbox, semantic status, thumbnail, timing must remain unchanged |
| Semantic/evidence/memory/decision async boundaries | feature-flagged/degraded | tracking remains available, but diagnostics and metadata projection are incomplete |
| Review/verification HTTP workflow | unavailable | only Python domain methods exist; no auth-gated routes or persistent review queue |
| UI review/status visibility | compatibility gap | `Home.razor` ignores most additive Phase 2–8 metadata and renders limited status |
| Correlation IDs | unavailable | no HTTP generation, propagation, echo, or structured request context |
| Health/readiness | partial | split services expose some probes; gateway has only static health, no dependency readiness/diagnostics |
| Structured logging/metrics | unavailable | raw prints/no correlation-aware logger; runtime diagnostics not exposed |
| FastAPI auth/CORS/upload security | production-pending | wildcard credentialed CORS, no route auth, unbounded reads/URLs/parameters |
| .NET auth/CORS/media | production-pending/legacy debt | JWT registered but controllers lack authorization; MinIO legacy public-read policy and unauthenticated image proxy |
| Phase 6 evidence security | policy implemented | private-by-default boundary must not be weakened by legacy catalog path |

## Required invariants

- `raw_track_id`, canonical session ID, and nullable opaque persistent ID remain separate; UI continuity uses canonical ID + generation with legacy raw-ID fallback.
- Candidate/provider accepted is never human verified; only authorized review actions with reason/evidence can verify. Manual `DoiTuong` save is not memory verification.
- Invalidated/deleted/rejected memory is excluded from retrieval; review mutations are revision-checked, idempotent, actor/correlation-audited, and partial storage failures become degraded/reconciliation state.
- Detection/tracking returns without waiting on semantic, memory, review, MinIO, Qdrant, or model load; stale/generation guards remain active.
- No raw images, base64, full prompts, secrets, tokens, or internal paths enter logs/errors; no private media becomes publicly readable.
- Legacy fields remain additive-compatible and candidate never renders as verified.
