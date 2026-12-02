# Phase 5 Audit

## Baseline

- Base: `c61c7ff` (Phase 4 merged into `main`, CI green)
- Branch: `phase-5/hybrid-vlm`
- Python: 3.12.10
- Existing providers: Qwen 2B and Qwen 4B profiles; LocateAnything is not a live split-service provider.

## Current semantic path

The split gateway (`services/inference-api/services/gateway.py`) performs detector and tracker calls synchronously, publishes tracks, then submits one selected Phase 4 evidence crop asynchronously to `services/inference-api/services/semantic_service.py`. The gateway uses a bounded single-worker executor and generation/session/revision guards. The semantic service owns a singleton `QwenBackend`, which prepares a persistent `QwenVlmBatchSession`, runs the compact-label prompt/parser, and returns legacy-compatible semantic dictionaries.

`services/inference-api/services/inference_config.py` is the service-owned model boundary. Public variants are `vlm_qwen2b` and `vlm_qwen4b`; request callers do not supply arbitrary checkpoints. `qwen_backend.py` owns model preparation, generation, quantization and cleanup. Existing UI compatibility is isolated in `compat_adapter.py`.

## LocateAnything paths

LocateAnything is used only by deferred/offline/research code under `packages/tracking/src/football_tracking/adaptive_tracking/`, `locate_tracking/`, and benchmark pipelines. It is not imported by the split production semantic service. Its optional dependency set is not part of the default inference image, it uses remote model code, and the NVIDIA model/license and resource constraints require explicit review. On an 8-GiB GPU it must not co-reside with Qwen and YOLO by default.

Phase 5 will expose a provider boundary and a disabled-by-default LocateAnything capability gate. Unit tests will never import or load LocateAnything weights or optional research dependencies.

## Missing abstraction

There is no provider-neutral request/result protocol, router, or bounded orchestration layer. Qwen-specific backend/parser/provenance details live directly in `semantic_service.py`; provider identity is hard-coded as Qwen. Phase 2 event contracts exist but the live service still emits compatibility dictionaries rather than normalized provider results.

## Compatibility constraints

- Preserve `vlm.split.v1`, legacy Qwen variants, `configured_model_ids()`, UI keys, evidence refs, session/canonical identity and accepted/status mapping.
- Preserve AST-extracted regression seams in `semantic_service.py` and `gateway.py`.
- Detection/tracking must publish without waiting for semantic inference.
- Provider results must never claim `verified`; verification remains a later workflow.
- `persistent_object_id` remains nullable and is never synthesized.

## Config and risk audit

Current Qwen profile resolution is environment-over-default profile. Phase 5 adds explicit runtime override > environment > task/deployment policy > code default for hybrid routing, without allowing arbitrary model paths. Risks include provider timeout/OOM, stale callbacks, queue saturation, LocateAnything license/trust-remote-code/resource gates, and accidental model loading from health probes. All are normalized into structured status/reason fields and tested with deterministic mock providers.
