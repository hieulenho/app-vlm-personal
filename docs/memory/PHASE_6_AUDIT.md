# Phase 6 Audit

## Baseline

- Branch: `phase-6/object-memory-rag`
- Base: `2babc9e0ee6726b196e32780e4882b83cac56eda`
- Base source: merged Phase 5 on `origin/main`; Phase 5 PR CI passed all six jobs.
- The remote Phase 6 branch existed at the same base and contained no Phase 6 commits before this work.
- Existing stashes were preserved and are not part of this branch.

## Existing seams

Phase 2 separates `raw_track_id`, session-scoped `canonical_track_id`, and optional `persistent_object_id`. Phase 4 provides bounded `EvidenceRecord`/`EvidenceHistory`; only selected evidence may be durable evidence. Phase 5 providers are candidate-only and carry provenance. Appearance embedding validation and deterministic mock utilities exist under `football_tracking.locate_tracking.appearance`.

## Gaps confirmed

There was no persistent object-memory domain, relational migration runner, Qdrant/vector adapter, verified-only retrieval, RAG context builder, deletion/reconciliation workflow, or memory write queue. The .NET `DoiTuong` catalog is a separate manual-save path and is not the automatic memory source. Python inference does not currently own MySQL or MinIO clients.

## Phase 6 boundary

The new Python memory package owns versioned metadata contracts and storage protocols. SQLite/in-memory implementations are the deterministic CI path. MySQL, private MinIO/S3, and Qdrant are optional adapters and must never be called from the frame-processing path. Realtime writes are candidate-only and asynchronous. Similarity produces ranked hypotheses, never ground truth; cross-session links require explicit review; production RAG contains verified, non-deleted memory only.

## Security and hygiene

No database, vector, media, cache, model weight, credential, or secret is committed. Qdrant and evidence storage are private/authenticated deployment concerns; no public bucket policy is introduced. Real retrieval evaluation is `DATA_REQUIRED` until a reviewed dataset and ground truth manifest exist.
