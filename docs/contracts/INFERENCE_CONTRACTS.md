# Inference Contracts

Phase 2 defines additive, versioned event contracts before any RAG, Object Memory, or Decision Model work.

## Event versions

| Event | Version |
|---|---|
| `DetectionEvent` | `detection.v1` |
| `TrackEvent` | `track.v1` |
| `SemanticEvidence` | `semantic_evidence.v1` |
| `SemanticLabel` | `semantic_label.v1` |
| `DecisionEvent` | `decision.v1` |

The existing service envelope `vlm.split.v1` remains supported by the compatibility adapter. New event classes live in `football_tracking.contracts` and are re-exported by `services.contracts`.

## Common fields

Events carry `schema_version`, `session_id`, `frame_id`, `timestamp`, `provider`, `model_id`, `model_version`, `taxonomy_version`, `confidence`, `uncertainty`, `status`, and (for semantic/decision records) `evidence_refs` and `prompt_version`.

`confidence` and `uncertainty` are finite values in `[0, 1]`. Timestamps must include a timezone and are normalized to UTC. `unknown` is a valid semantic result; it is not a transport failure.

## Identity fields

- `raw_track_id` is the transient integer emitted by the tracker.
- `canonical_track_id` is session-scoped and stable across an allowed short occlusion.
- `persistent_object_id` is optional and is only supplied by an explicit persistence binding. It is never derived from either tracker ID.

The legacy `track_id` integer remains in gateway rows for the current Blazor/browser UI. New consumers should use `canonical_track_id`.

## Evidence and provenance

Semantic results include provider/model/version, taxonomy and prompt versions, timestamps, evidence references, label revision, and uncertainty. A `verified` `SemanticLabel` cannot be constructed without at least one evidence reference. A candidate, unknown, rejected, or stale result is never serialized as legacy `accepted`.

## Compatibility

`services/compat_adapter.py` projects versioned rows to the existing keys: `track_id`, `bbox`, `class_name`, `ten_doi_tuong`, `nhan`, `semantic_status`, `image_data`, `thumbnail_frame`, `worker`, and `timing`. The mapping is additive:

- `verified` -> legacy `accepted`
- `pending` -> legacy `pending`
- `candidate` -> legacy `waiting`
- `rejected`, `unknown`, `stale` -> legacy `unknown`

The API forwards `schema_version`, `session_id`, `generation_id`, `timing`, and identity diagnostics without removing existing fields.

## Stale updates

Semantic cache updates are ordered by label revision, then frame/timestamp. A result from an older revision or session must not replace a newer cached result. Reset rotates the gateway session and generation boundary.
