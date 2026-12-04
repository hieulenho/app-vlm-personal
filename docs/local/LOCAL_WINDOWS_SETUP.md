# Local Windows Realtime Demo Setup

## Prerequisites

- Windows 10/11 with Docker Desktop in **Linux container mode**;
- NVIDIA display driver and Docker GPU support (`docker run --gpus all ... nvidia-smi`);
- at least the disk/RAM/VRAM required by the selected YOLO and Qwen models;
- a browser that supports `navigator.mediaDevices.getDisplayMedia` (Chrome/Edge).

This repository has not been run on the target laptop by CI. If Docker/GPU/model cache is
missing, the result is `DOCKER_REQUIRED`, `WEIGHTS_REQUIRED`, or `HARDWARE_REQUIRED`, not
synthetic latency or ID-stability evidence.

## One-command startup

From repository root, copy the template and review device/model values:

```powershell
Copy-Item .env.local.example .env.local
.\deploy\demo-up.ps1
```

The script checks Docker, preserves an existing `.env.local`, builds the local stack,
waits for gateway readiness, and prints the web URL. Qwen is downloaded only when the
`qwen` profile is requested:

```powershell
.\deploy\demo-up.ps1 -WithQwen
```

Open `http://127.0.0.1:18080`, choose the screen-share source, and allow the browser
permission. The default core stack keeps YOLO/tracking available even when Qwen is not
started; the UI must show semantic degraded/pending status rather than stopping tracking.

## Stop/restart

```powershell
.\deploy\demo-stop.ps1
# Only when deliberately deleting model/runtime cache:
.\deploy\demo-stop.ps1 -RemoveVolumes
```

Do not remove named volumes during ordinary restart. Inspect logs with:

```powershell
docker compose --env-file .env.local -f deploy/docker-compose.local.yml logs -f vlm-inference-api vlm-yolo vlm-tracking
```
