# Rollback and Incident Response

## Release rollback

1. Freeze promotion and capture correlation/incident ID.
2. Dry-run prior immutable image/model/config target; verify hashes and schema/taxonomy compatibility.
3. Confirm target exists and rollback authorization/evidence.
4. Switch pointer atomically, restart boundedly, warm up explicitly, and verify core readiness/degraded semantic behavior.
5. Preserve current/failed artifacts and audit from/to hashes; do not delete or overwrite.

## Storage/schema incident

Stop destructive writes, preserve audit/log manifests, take a safe backup, restore into a clean target, verify migration checksums/row/content parity, reconcile vector/blob projections, then decide forward repair or rollback. If restore target fails, leave current deployment untouched.

## Credential/media incident

Revoke/rotate API, review, internal, database, MinIO, Qdrant, and camera credentials; isolate private evidence access; preserve redacted correlation logs and hash-chained audit records; remove no evidence until retention/legal policy authorizes it.
