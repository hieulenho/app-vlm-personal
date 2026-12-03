# Memory Contracts

Phase 6 defines `object_memory.v1`, `vector_memory.v1`, and `retrieval_contract.v1` in `football_tracking.memory.contracts`.

`PersistentObject` owns an opaque persistent ID. It is never derived from a raw track ID, canonical track ID, bounding box, label, or similarity hash. `ObjectObservation` remains session-scoped and cannot self-promote to verified. Verification requires an explicit event with actor, reason, timestamp, and selected evidence references.

`RetrievalRecord` is accepted only for verified, non-invalidated, non-deleted memory and carries the mandatory disclaimer `similarity_hint_not_ground_truth`. `RAGContext` is bounded and its digest is deterministic. Similarity is not ground truth and `decision_allowed` is intentionally absent from this layer.
