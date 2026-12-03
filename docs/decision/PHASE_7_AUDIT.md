# Phase 7 Audit: Decision Policy and Orchestrator

## Baseline

- Branch: `phase-7/decision-orchestrator`
- Base: `3143f18e5d0e1a0aa669f1a6bd3d0379a96dd994`
- Base source: Phase 6 PR #6 merge on `origin/main`; post-merge CI run `47035434637` was green.
- Working tree: clean before Phase 7 changes.
- Existing stashes preserved:
  - `stash@{0}`: pre-Phase-2 local README
  - `stash@{1}`: pre-Phase-1 local UI/capture work

## Contract versions audited

- Core event contracts: `vlm.contracts.v1`, `detection.v1`, `track.v1`, `semantic_evidence.v1`, `semantic_label.v1`, `decision.v1`.
- Wire envelope: `vlm.split.v1`.
- Evidence: `evidence.v1`.
- Phase 5: `semantic_provider_request.v1`, `semantic_provider_result.v1`.
- Phase 6: `object_memory.v1`, `vector_memory.v1`, `retrieval_contract.v1`.
- Phase 7 will add `decision_contract.v1`, `decision_policy.v1`, and `decision_trace.v1` without replacing existing wire versions.

## Current statuses and signals

- `EventStatus`: `pending`, `candidate`, `verified`, `rejected`, `unknown`, `stale`.
- `IdentityStatus`: `new`, `continued`, `reattached`, `ambiguous`.
- Evidence status: `candidate`, `selected`, `rejected`, `expired`, `invalid`; only selected evidence may support downstream processing.
- Provider health: ready, degraded, unavailable, disabled, license-blocked; routing exposes selected provider, fallback, attempted providers, and blocked reasons.
- Phase 6 retrieval is verified-only, bounded, and carries `similarity_hint_not_ground_truth`; it is advisory, never identity ground truth.

## Existing logic and compatibility seams

- Evidence quality and selection are implemented in `football_tracking.evidence.selector`; selected records contain quality components, frame/hash metadata, and evidence revisions.
- Gateway semantic retry is bounded by pending count, retry frame interval, cooldown, session/generation fencing, and `semantic_update_is_newer`. Existing retry attempts are not a decision policy and have no unified action/reason trace.
- Unknown and parse errors are valid safe outcomes in `semantic_service.py` and `QwenProvider`; the legacy direct path can still emit `verified`/`accepted=True`, so Phase 7 must normalize provider output before policy evaluation without breaking AST-extracted regression tests.
- `DecisionEvent` exists as a Phase 2 placeholder but is not runtime-wired and currently lacks the Phase 7 action/trace fields and verified-evidence guard.
- Gateway output and `compat_adapter.py` are compatibility code: `vlm.split.v1` and existing UI fields must remain unchanged. Only verified may map to legacy accepted; candidate must never render as verified.
- `_semantic_done` is AST-extracted with a minimal `__new__` instance in regression tests; new runtime collaborators must be accessed defensively with `getattr` and must not be required in that path.

## Phase 7 scope classification

| Area | Classification | Policy |
|---|---|---|
| Rule evaluation and state transitions | implemented in this phase | deterministic, versioned, traceable |
| Provider and retrieval calls | integration boundary | injected/async; no UI direct calls |
| Decision runtime | feature-flagged | off/shadow/enforce; off by default |
| Memory unavailable or degraded | degraded | never blocks tracking; no confidence fabrication |
| Unverified retrieval | research-only | cannot affect production action/status |
| Human verification | human-review-required | never simulated by policy |
| Real-world decision accuracy | DATA_REQUIRED | requires reviewed decision ground truth |
| Decision Model training/continual learning | out of scope | no weights or training artifacts |
| Vehicle control/autonomy | out of scope | no actuation, braking, routing, or planning |

## Invariants to preserve

1. `raw_track_id`, session-scoped `canonical_track_id`, and nullable opaque `persistent_object_id` remain separate; no automatic identity merge or ID synthesis.
2. Providers never self-promote to verified. Decision `accepted` is not human verification and does not auto-verify Phase 6 memory.
3. Verified output requires selected, sufficient, fresh evidence and an explicit verification prerequisite; retrieval similarity cannot satisfy that prerequisite.
4. Old session/generation/revision/evidence results cannot overwrite newer decisions.
5. Decision, semantic, memory, and provider failures degrade to traced candidate/unknown/defer/stale outcomes without blocking detection/tracking.
6. No raw image, secret, or sensitive prompt is logged; traces are bounded and deterministic.
