# Phase 4 Scope

Phase 4 adds a bounded evidence-selection layer before split semantic inference. It covers crop validation, quality scoring, temporal spacing, duplicate suppression, canonical/session history, selected-evidence provenance, asynchronous gateway integration and deterministic lifecycle tests.

The selector does not verify labels, assign persistent identities, store Object Memory, or optimize production quality from real data. Fixture metrics are only engineering checks; real evidence coverage/quality is `DATA_REQUIRED` until reviewed multi-sequence data is available.

Out of scope: RAG, Qdrant, Object Memory, Decision Model, model weights, video/dataset commits and large UI changes. The existing monolithic semantic queue remains compatible; this phase focuses on the split gateway seam and keeps tracking output independent of VLM completion.
