# Local Realtime Runbook

## Startup checks

1. Run `nvidia-smi` on Windows.
2. Run `docker info` and verify Docker Desktop Linux containers.
3. Run `docker compose --env-file .env.local -f deploy/docker-compose.local.yml config --quiet`.
4. Start with the PowerShell script below.

Use the actual command:

```powershell
.\deploy\demo-up.ps1
```

The gateway readiness endpoint is `http://127.0.0.1:8000/api/v1/ready`; the browser URL
is `http://127.0.0.1:18080`. Core readiness is unavailable until YOLO and tracking are
ready. Semantic unavailability is allowed to produce `200 degraded`.

## Screen-share lifecycle

The browser sends one bounded in-flight JPEG request at a time. New sessions get a client
session/generation token; reset/stop aborts stale work. Detection/tracking response data
contains raw and canonical IDs. `persistent_object_id` remains nullable. Qwen results are
merged asynchronously and are discarded when their session/generation/label revision is
stale.

The UI status can show pending, candidate, accepted-compatible, unknown, or degraded
semantic states. Accepted semantic output is not human verification.

## Diagnostics

Inspect the gateway response and logs for timing, worker status/model, session/generation,
frame age, dropped frames, queue/retry state, and identity diagnostics. Do not paste raw
frames, access tokens, credentials, full prompts, or model cache contents into issue
reports.

## Honest acceptance

A real laptop run must record raw redacted logs outside git for a 15-minute screen-share
session, queue behavior, restart/timeout behavior, OOM state, and manual identity review.
This repository does not fabricate those values. Without the actual Docker/NVIDIA laptop,
mark hardware/runtime acceptance `HARDWARE_REQUIRED`.
