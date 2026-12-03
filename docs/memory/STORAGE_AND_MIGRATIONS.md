# Storage and Migrations

The migration namespace is `memory_*` and is disjoint from the legacy .NET tables. SQLite migration `0001_initial_object_memory.sql` is used by CI/local deterministic tests; the MySQL DDL is an explicit adapter boundary and is not applied by `EnsureCreatedAsync`.

`MigrationRunner` records a SHA-256 checksum per migration and rejects a changed applied migration. Re-running an unchanged migration is a no-op. Runtime databases must be supplied through deployment configuration and are never committed.

Relational metadata is authoritative. Vector and evidence stores are projections. Reconciliation is dry-run by default and repairs stale/unverified vector records idempotently. A production Qdrant adapter must use versioned collection/payload metadata and mandatory verification filters; a production evidence adapter must use private authenticated MinIO/S3. Neither is required by realtime tracking or CI.
