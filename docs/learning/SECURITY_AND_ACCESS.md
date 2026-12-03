# Security and Access

Dataset export, training, registration, promotion, and rollback are offline/admin operations. Mutations require an actor, correlation/request identity, reason, benchmark evidence, and idempotency. Public unauthenticated mutation routes are prohibited.

Exports default to metadata/content hashes, not media. Secrets, raw prompts, image payloads, credentials, caches, weights, and runtime artifacts are redacted or excluded. Evidence storage remains private and retention/tombstone policy applies.
