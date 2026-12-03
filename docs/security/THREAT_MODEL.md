# Phase 10 Threat Model

| Threat | Boundary/control |
|---|---|
| Unauthenticated mutation | API/review/internal token gates, fail-closed production mode |
| CORS credential abuse | explicit origin allowlist and TLS/reverse proxy |
| SSRF/local file read | stream/capture scheme+host allowlist and bounded URLs |
| Upload/resource exhaustion | byte/pixel/frame/filename limits and queue/timeouts |
| Model supply-chain tampering | allowlist, pinned revision, SHA-256, license/trust-remote-code gate |
| Secret/media leakage | secret injection, redacted logs/errors, private evidence proxy |
| Worker compromise | private networks, non-root, read-only mounts, no-new-privileges/cap drop |
| Data loss/rollback failure | hashed backups, restore drill, immutable artifacts, dry-run rollback |
| Semantic/storage outage | bounded queues and fail-open tracking with degraded status |
