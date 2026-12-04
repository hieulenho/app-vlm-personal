# Local Troubleshooting

## Docker or GPU unavailable

Run `docker info` and a small `--gpus all` probe. If Docker is absent or the NVIDIA
runtime is not available, the demo cannot claim realtime GPU behavior: report
`DOCKER_REQUIRED` or `HARDWARE_REQUIRED`.

## Gateway is unavailable

Check:

```powershell
docker compose --env-file .env.local -f deploy/docker-compose.local.yml ps
docker compose --env-file .env.local -f deploy/docker-compose.local.yml logs vlm-model-init vlm-yolo vlm-tracking vlm-inference-api
```

The model initializer must complete before YOLO/tracking. A missing or invalid checkpoint
is an actionable startup error, not a successful degraded state for core detection.

## Qwen is degraded

Core tracking can run without the Qwen profile. Start with `-WithQwen` only after the
selected model cache has enough disk/VRAM. Qwen timeout, parse failure, or unavailable
worker must leave detection/tracking visible and expose pending/candidate/unknown or
degraded status.

## Browser cannot share screen

Use a current Chrome/Edge on a secure origin or localhost and grant the picker permission.
Stop the previous session before retrying. Browser cancellation is expected to leave the
UI stopped; it must not leave an old request loop active.

## Cache reset

Normal stop/restart preserves named volumes. To intentionally redownload models:

```powershell
.\deploy\demo-stop.ps1 -RemoveVolumes
```

This deletes local model/runtime cache and can require a large download. Never commit the
cache or model files.
