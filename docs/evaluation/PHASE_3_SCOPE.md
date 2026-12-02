# Phase 3 Scope

Phase 3 establishes a trustworthy evaluation framework, not a new production accuracy claim. It covers versioned dataset manifests, annotation contracts, vehicle taxonomy, split-leakage validation, deterministic detection/tracking/identity/semantic/calibration metrics, latency/resource schemas, provenance-tracked reports and fixture tests.

The committed fixture is intentionally tiny and synthetic. It must not be used to claim production performance. Subtype, color, unknown-rejection and real resource metrics require reviewed multi-sequence data and are `DATA_REQUIRED` until provisioned.

Out of scope: RAG, Qdrant, Object Memory, Decision Model training/inference, model-weight changes, credentials, video/media commits and large UI changes. Existing TrackEval and semantic evaluators remain available; this phase adds a deterministic contract-level harness around them rather than replacing their production integrations.

## Migration note

The standalone taxonomy version `traffic.vehicle.v1` consolidates labels currently duplicated in task YAML files. Existing task files remain compatible. Future annotation migrations should record old-to-new aliases and retain the original source label in provenance.
