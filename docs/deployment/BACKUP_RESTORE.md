# Backup and Restore

Backups are private, timestamped, and accompanied by a SHA-256 manifest. Never commit backup contents or secrets.

- SQLite memory: use the SQLite backup API while WAL is active; do not copy a live database file blindly. Verify migration ledger, row counts, hashes, and audit chain after restore.
- MySQL: use a transactional dump procedure for the legacy and memory namespaces; protect credentials outside the dump and verify schema/version parity.
- Private MinIO/evidence: versioned authenticated sync with content-hash manifest and retention/tombstone awareness.
- Qdrant: authenticated collection snapshot or rebuild from authoritative relational metadata/evidence; vectors are never the source of truth.
- File registry/release metadata: back up registry pointer plus immutable artifact/hash manifest.

A clean-environment restore drill is required before production claims. Current Phase 10 coverage is mock/dry-run and production storage is `PRODUCTION_PENDING` where no service is configured. Restore failures must not overwrite the current deployment.
