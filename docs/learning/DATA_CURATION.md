# Data Curation

The only default training source is the relational verified-memory boundary. Samples must be `VerificationStatus.VERIFIED`, non-deleted/non-invalidated, retention-valid, evidence-bearing, reviewed by an identified actor, taxonomy-valid, and content-hashed. Candidate, unverified, pending, unknown, rejected, stale, invalidated, transient, vector-only, and runtime decision data are excluded.

Curation is offline, deterministic, dry-run capable, and emits explicit rejection reasons. It does not materialize public media or run from realtime tracking.
