# Rollback Runbook

Use an immutable prior release, not `latest` or artifact deletion. Dry-run first: verify target image digest, model/checkpoint hash, config/release manifest, taxonomy/schema compatibility, and rollback authorization. Apply only after validation; switch the active pointer atomically, preserve all artifacts, restart/warm-up boundedly, and verify core readiness plus degraded semantic behavior.

If target is missing or hash/schema validation fails, leave the current release untouched and report failure. Record actor, reason, incident/correlation ID, from/to release, hashes, and verification evidence.
