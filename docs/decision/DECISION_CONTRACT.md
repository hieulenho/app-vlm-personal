# Decision Contract

Phase 7 adds `decision_contract.v1`, `decision_policy.v1`, and `decision_trace.v1` under `football_tracking.decision`. Existing `decision.v1` and `vlm.split.v1` remain compatible.

`DecisionRequest` is an immutable snapshot of identity, selected evidence, normalized semantic output, verified-only retrieval hints, resource/queue state, and generation/session context. `DecisionResult` includes action, existing `EventStatus`, reason codes, provenance, revisions, and trace. `accepted` is true only for `verified`; a provider candidate cannot self-promote.

Retrieval records are advisory similarity hints and never ground truth, verification evidence, or an identity-binding mechanism. `persistent_object_id` is nullable and read-only. Decision output cannot auto-verify Phase 6 memory or confirm a cross-session link.
