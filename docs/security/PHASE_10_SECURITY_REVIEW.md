# Phase 10 Security Review

## Required production controls

- Fail-closed API/review/internal auth and constant-time token comparison.
- Explicit CORS allowlist; no wildcard credentialed CORS.
- Private split network; no public MySQL/MinIO/Qdrant/worker ports.
- Upload byte/pixel/MIME/filename limits, stream/capture SSRF allowlist, bounded timeouts, and generic redacted errors.
- Private authenticated evidence/media access with path confinement; no public-read bucket or external fallback redirect.
- Non-root containers, read-only model mounts, isolated writable runtime volumes, no-new-privileges, dropped capabilities, log rotation, and explicit LAN/TLS policy.
- Secrets injected outside git with rotation procedure.

Legacy .NET catalog/auth/public-MinIO behavior is separate security debt and must not be reused for Phase 6 evidence. No new deployment is production-ready until this review, license review, and restore/rollback evidence pass.
