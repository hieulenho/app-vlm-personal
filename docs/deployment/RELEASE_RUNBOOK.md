# Release Runbook

1. Validate clean checkout, release manifest, image/model/config hashes, license approval, secrets injection, and compose profile.
2. Build/scan images without downloading unpinned weights; generate SBOM/license references when tooling is available.
3. Deploy staging with immutable references; run bounded warm-up and liveness/readiness/model-ready checks.
4. Run deterministic smoke and degraded dependency tests; confirm detector/tracker remain available when semantic/storage is unavailable.
5. Execute canary with configured monitoring and rollback target. Production promotion is an explicit operator action, not a healthcheck side effect.

Missing hardware/SBOM/telemetry is marked `DATA_REQUIRED` or `PRODUCTION_PENDING`.
