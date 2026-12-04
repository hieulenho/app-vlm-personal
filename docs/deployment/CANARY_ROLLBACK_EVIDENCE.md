# Canary and Rollback Evidence

`tools/release/rollback_dry_run.py` validates an immutable image digest, model revision,
configuration hash, taxonomy version, and release identity without mutating the current
pointer. Dry-run output preserves the current target. An apply request requires an actor,
reason, and evidence reference; this repository does not apply a live rollback.

A staging operator must still provide a canary rehearsal with immutable image/model/config
references, schema compatibility, health/readiness observations, traffic/error/latency
telemetry, rollback trigger, current-target preservation, and post-rollback verification.

Current status: **`PRODUCTION_PENDING`** — no staging target or live canary evidence is
available. No production tag or promotion is created by RC1 remediation.
