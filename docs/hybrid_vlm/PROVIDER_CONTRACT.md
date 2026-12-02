# Provider Contract

`semantic_provider_request.v1` normalizes session/generation/canonical identity, frame/revision, task, variant, evidence refs/frames/metadata, image reference, taxonomy/prompt versions and deadline. Legacy `/v1/label` payloads are accepted through `from_wire_payload`.

`semantic_provider_result.v1` carries provider/model/version/quantization, status, reason code, labels/attributes, confidence/uncertainty, evidence refs, routing, timing, error detail and timestamps. Provider `accepted` is not `verified`; a provider result never creates a persistent ID.

The service wire adapter retains existing `vlm.split.v1` fields and UI compatibility fields while adding provider metadata.
