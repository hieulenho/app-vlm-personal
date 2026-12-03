# Reconciliation and Retention

Run reconciliation dry-run first. Relational metadata is authoritative; inspect stale/missing/orphan vectors, evidence blobs, and audit chain. Apply only idempotent repairs with an audit record and operator correlation ID.

Retention lifecycle: candidate expiry → soft invalidation/tombstone → configured grace period → explicit hard purge of relational/vector/private evidence projections → audit tombstone. Verified retrieval must filter retention expiry, invalidation, and deletion immediately. A missing store or failed purge remains `degraded/pending` and is escalated; it is never reported as complete.
