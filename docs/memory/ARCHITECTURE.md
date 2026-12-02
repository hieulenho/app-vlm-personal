# Object Memory Architecture

The memory package is an opt-in boundary outside the synchronous detector/tracker path.

- Relational metadata is the source of truth for persistent objects, observations, verification, deletion, and provenance.
- Evidence blobs and vectors are subordinate projections and may be absent or degraded.
- Realtime provider output is written only as candidate/unverified data through a bounded asynchronous queue.
- Similarity ranks hypotheses; it never creates a verified label or persistent identity.
- Cross-session matches create explicit candidate links and require review before binding.
- Retrieval performs a vector filter followed by a relational verification/deletion check.
- RAG context is bounded, deterministic, sanitized, provenance-bearing, and reference-only. It does not implement a Decision Model.

SQLite and in-memory implementations are used by CI. Qdrant, MySQL, and MinIO are optional authenticated adapters and are never required for tracking.
