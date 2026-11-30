# APP VLM Personal

**APP VLM Personal** is a personal, development-laptop-focused realtime traffic VLM platform. It is the clean monorepo merge of two complementary projects:

- [`D:/APP_VLM`](https://github.com/hieulenho/app-vlm-personal) — the full application shell: FastAPI public API, split inference services, Blazor operator UI, ASP.NET persistence API, MySQL/MinIO integration, Windows capture support, Docker deployment and browser capture.
- [`F:/Tracking`](https://github.com/hieulenho/yolo26m_BoTSORT-reID_Qwenvl4B-Locate-Anything3B) — the tracking research/core project: task-driven configuration, TrackTrack/BoT-SORT/OC-SORT/ByteTrack/DeepSORT adapters, ReID profiles, temporal stabilization, semantic evidence queues, Qwen/LocateAnything integrations, benchmark tooling and the larger regression suite.

The result is one personal source tree with one tracking core, one product runtime, one UI, one CI surface and one release namespace. Customer/Laptop-B images under `hieulenho/vlm-*` are intentionally not overwritten; personal images use `hieulenho/app-vlm-*`.

> **Performance promise:** the personal runtime is **latest-frame low-latency realtime**, not a hard 30/60 FPS guarantee. When inference is busy, stale frames are dropped instead of queued indefinitely. Actual FPS and latency depend on GPU/CPU, display resolution, object count, model profile and thermal state. The UI exposes telemetry so the result is measurable rather than guessed.

---

## What the application does

- Captures an uploaded traffic video, browser-shared extended display, webcam/OBS stream or DirectShow/HDMI source.
- Detects road users with YOLO26/Ultralytics.
- Tracks objects with TrackTrack, motion/GMC cues and optional CNN appearance ReID.
- Stabilizes short detector class flips with temporal history.
- Maps transient raw tracker IDs to conservative canonical identities with `IdentityResolver` when a short gap is geometrically plausible.
- Sends bounded evidence asynchronously to Qwen3-VL for deeper labels such as vehicle type and color.
- Keeps accepted semantic labels attached to canonical identity instead of blindly losing them on every raw-ID transition.
- Provides live and historical object lists, label hide/show, manual editing and saving.
- Persists manually saved objects through the ASP.NET API, MySQL and MinIO.
- Retains legacy FastAPI detection/video/stream routes and direct capture lifecycle routes.

---

## Vertical architecture

```mermaid
flowchart TD
    subgraph Laptop[Development laptop]
      Display[Extended display]
      Browser[Blazor operator UI\ngetDisplayMedia / video upload]
      Capture[Optional CaptureBridge\nDirectShow or host MJPEG]
    end

    Display -->|explicit browser permission| Browser
    Browser -->|latest frame only| Gateway[FastAPI gateway\npublic /api/v1 contract]
    Capture -->|host.docker.internal MJPEG| Gateway
    Video[Uploaded video] --> Browser

    Gateway --> Detector[YOLO service\nYOLO26 detector]
    Gateway --> Tracker[Tracker service\nTrackTrack + ReID\nclass stabilization + IdentityResolver]
    Gateway --> Semantic[Qwen service\n2B FP16 or 4B 8-bit\nasync bounded worker]
    Gateway --> Browser
    Browser --> Persistence[ASP.NET Core API]
    Persistence --> MySQL[(MySQL)]
    Persistence --> MinIO[(MinIO object storage)]

    Core[packages/tracking\nconfigs + algorithms + tests + benchmarks] -. mounted/built into .-> Detector
    Core -.-> Tracker
    Core -.-> Semantic
```

### Frame lifecycle

1. The browser obtains a frame from the selected source.
2. A low-latency preset optionally downsizes and JPEG-encodes it.
3. Only one client inference request is in flight; newer frames supersede stale work.
4. The gateway sends the frame to YOLO, then sends detections plus the frame to TrackTrack.
5. Tracker output contains `track_id` (canonical), `raw_track_id`, identity status and confidence.
6. The gateway publishes boxes immediately; Qwen semantic inference is asynchronous.
7. Qwen results update the canonical semantic cache when ready.
8. The UI renders boxes, labels, telemetry and the current/all-object lists.
9. Manual save flows go through ASP.NET API to MySQL/MinIO.

---

## Repository layout

```text
packages/tracking/              Merged F:/Tracking core, configs, tests, docs, benchmarks
services/inference-api/         FastAPI gateway + YOLO/tracker/Qwen services
services/capture-bridge/        Optional Windows DirectShow/latest-frame bridge
apps/web/                       Blazor frontend + ASP.NET Core persistence API
deploy/                         Personal published/dev Compose files
docs/                           Architecture and laptop/release runbooks
tools/                          Traffic smoke tests and utilities
.github/workflows/ci.yml        Python, browser, .NET and Compose CI
```

### Why `packages/tracking` is separate

The tracking project has its own task/config/test ecosystem and can be evaluated independently. The product services consume it through `FOOTBALL_TRACKING_ROOT`/`TRACKING_ROOT` and the Docker image copies it to `/opt/tracking`. Keeping this boundary preserves the research suite while making the application build reproducible from one repository.

---

## Realtime profiles

| Profile | Use | Trade-off |
|---|---|---|
| `traffic_demo_realtime.yaml` | Personal quality demo: YOLO26s, 768 input, TrackTrack CNN ReID, canonical identity continuity | Better detection/identity quality, higher latency and VRAM |
| `traffic_realtime.yaml` | Leaner compatibility/realtime fallback | Lower compute cost, less detector quality |
| `traffic_vehicles_yolo26s_quality_benchmark.yaml` | Offline quality benchmark | Measurement profile, not a live-FPS promise |

Qwen profiles:

- `vlm_qwen2b`: lower resource cost, recommended first run.
- `vlm_qwen4b`: 8-bit quality profile, higher VRAM/latency.
- `vlm_yolo26_only`: detection/tracking-focused run without deep semantic generation.

The tracker has two identity layers:

1. **Raw tracker ID** — the TrackTrack/Ultralytics segment identifier.
2. **Canonical ID** — a session-local stable identity used by the gateway semantic cache. Reattachment is conservative: motion, class family, size and ambiguity gates must pass; uncertain candidates become new identities instead of receiving the wrong vehicle label.

---

## Run on the development laptop

### Prerequisites

Required:

- Windows 11
- Docker Desktop with Linux containers and GPU support if using CUDA
- Python 3.12 for local tests/tools
- Node.js for the browser contract test

**The .NET SDK is not required on the host.** The Blazor/ASP.NET projects remain in the repo and are built by Docker images and GitHub Actions using `.NET 9 SDK` containers/runners. Install the SDK locally only if you want local IDE compilation.

Model weights and Hugging Face caches are intentionally ignored by Git. Provision them under local `models/yolo` and `models/hub`.

### Published personal stack

```powershell
Set-Location 'D:\APP_VLM\.personal-staging\app-vlm-personal'

$env:VLM_PROFILE = 'traffic_demo_realtime.yaml'
$env:VLM_PORT = '18080'
$env:YOLO_MODELS_DIR = 'D:\APP_VLM\models\yolo'
$env:VLM_MODEL_CACHE = 'E:\VLM app\handoff\VLM-Portable-20261020\models\hub'

& 'E:\Docker\Docker\resources\bin\docker.exe' compose `
  -f 'deploy\docker-compose.yml' up -d
```

Open:

```text
http://localhost:18080
```

Check:

```powershell
& 'E:\Docker\Docker\resources\bin\docker.exe' compose -f deploy\docker-compose.yml ps
Invoke-WebRequest http://localhost:8000/api/v1/health -UseBasicParsing
```

### Local dev build stack

Use the repo-root build override when iterating on source:

```powershell
& 'E:\Docker\Docker\resources\bin\docker.exe' compose `
  -f deploy\docker-compose.yml `
  -f deploy\docker-compose.dev.yml `
  up -d --build
```

The dev override builds inference services from the monorepo root and mounts ignored local model directories. It does not put weights into Git.

### Extended display

1. Open the app on `http://localhost:18080`.
2. Choose **Thiết lập → Màn hình mở rộng (máy phát triển)**.
3. Select the secondary monitor in the browser permission dialog.
4. Keep the app browser on the primary monitor to avoid hall-of-mirrors feedback.
5. Use **Low-Latency** for freshest display; use Balanced/Quality only if the laptop has headroom.
6. Stop sharing from the browser bar to stop the source cleanly.

The browser path is preferred for personal development because it requires explicit user permission and does not alter customer/Laptop-B CaptureBridge behavior. Direct HDMI/USB CaptureBridge remains available as a separate source.

---

## Testing

From the personal repo root:

```powershell
# Fast API regressions
$env:PYTHONPATH = "$PWD\packages\tracking\src;$PWD\services\inference-api"
python -m unittest discover -s services/inference-api/tests -p 'test_*.py'

# Browser capture contract
node services/inference-api/tests/test_capture_browser.cjs

# Tracking core (requires dev dependencies)
python -m pytest -q packages/tracking/tests

# Python compile gate
python -m compileall -q packages/tracking/src services/inference-api services/capture-bridge

# Compose syntax
& 'E:\Docker\Docker\resources\bin\docker.exe' compose -f deploy/docker-compose.yml config
& 'E:\Docker\Docker\resources\bin\docker.exe' compose -f deploy/docker-compose.dev.yml config
```

The GitHub workflow additionally builds the `.NET 9` solution in a runner/container; host absence of the SDK does not disable the persistence/UI build gate.

For an authorized traffic video smoke test:

```powershell
python tools/smoke_test_traffic.py `
  'F:\videos\youtube_traffic_monitoring_exploratory_60s.mp4' `
  'http://localhost:18080'
```

Measure FPS, RTT, frame age, dropped frames, ID continuity and semantic queue state. Do not interpret `pending` as semantic accuracy and do not claim fixed FPS without a measured hardware protocol.

---

## Docker Hub personal images

Personal images use a separate namespace:

```text
hieulenho/app-vlm-split-base
hieulenho/app-vlm-gateway
hieulenho/app-vlm-yolo
hieulenho/app-vlm-tracking
hieulenho/app-vlm-qwen
hieulenho/app-vlm-dotnet-api
hieulenho/app-vlm-frontend
```

This avoids overwriting the pre-existing customer/Laptop-B namespace `hieulenho/vlm-*`. Build/push only after tests and Compose validation pass. The `.NET` images build their projects in Docker using the `.NET 9 SDK` stage; no host SDK is required.

---

## Related source project

The tracking algorithms, task profiles, semantic queues, benchmark methodology and larger test suite originated in:

<https://github.com/hieulenho/yolo26m_BoTSORT-reID_Qwenvl4B-Locate-Anything3B>

This personal repository is the integrated product form: the tracking research core is packaged under `packages/tracking`, while the full inference/UI/persistence/capture product is under `services/`, `apps/` and `deploy/`.

---

## Limitations and safety boundaries

- No fixed FPS guarantee; latest-frame mode prioritizes freshness and may drop frames.
- Qwen deep labels are asynchronous and can remain pending/unknown when inference is slower than object arrival.
- IdentityResolver is conservative and can create a new canonical ID rather than risk a false merge.
- Extended display capture requires explicit browser permission and can mirror the app if the user selects the wrong surface.
- The repository excludes weights, datasets, credentials and runtime outputs; users provision those locally or through an approved artifact workflow.
