# Backup and Restore Evidence

## RC1 engineering rehearsal

SQLite rehearsal tooling is implemented in `tools/release/memory_backup.py`:

- backup uses SQLite's online `Connection.backup` API and is safe with WAL mode;
- the manifest records schema version, SHA-256, and `PRAGMA integrity_check`;
- restore verifies all values before writing a temporary target and atomically replacing
  the destination; failed verification leaves the destination untouched.

The rehearsal result is `DRY_RUN_PASS` only for the local SQLite path. It is not evidence
that MySQL, MinIO, Qdrant, registry/config, retention, or audit reconciliation can be
restored in production.

## External evidence required

An operator-owned staging environment must run clean restore and reconciliation drills
for MySQL, MinIO, Qdrant, and registry/config. The evidence bundle must contain source
and target immutable identifiers, schema/migration versions, object/vector/relational
counts, audit-chain verification, SHA-256 manifests, timestamps, actor, and redacted
logs. Live credentials and dumps must remain outside git.

Current status: **`PRODUCTION_PENDING`** — no external production-store restore evidence
is present.
