# Canary Runbook

Canary is staging-only until real deployment telemetry exists. Pin a candidate release and prior rollback target, warm it explicitly, run smoke/degraded tests, observe error/timeout/queue/resource signals, and compare against the current release. Do not promote on a narrow synthetic benchmark alone. Missing real telemetry is `DATA_REQUIRED`.
