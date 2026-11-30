# APP VLM Personal

APP VLM Personal is a traffic video analysis platform for a development laptop. It detects road users with YOLO26, tracks them with TrackTrack + CNN-ReID, and uses Qwen3-VL to refine vehicle labels asynchronously. A Blazor operator UI displays detections, track IDs, labels, and capture telemetry. An ASP.NET Core API handles manually saved records and media through MySQL and MinIO.

## Project origins

| Source project | What it contributes |
| --- | --- |
| **APP VLM** | The FastAPI gateway, split inference services, browser and Windows capture, Blazor UI, persistence API, and Docker deployment. |
| **Tracking** | The reusable tracking package, task profiles, TrackTrack and BoT-SORT ReID adapters, semantic evidence processing, LocateAnything grounding, tests, and benchmarks. [Upstream Tracking repository](https://github.com/hieulenho/yolo26m_BoTSORT-reID_Qwenvl4B-Locate-Anything3B) |

The personal runtime uses TrackTrack + CNN-ReID in its demo profile. BoT-SORT, other tracker adapters, and the LocateAnything-3B evaluation pipeline are available under [the Tracking package](packages/tracking/).

## How a frame moves through the system

```mermaid
flowchart LR
    Browser["Blazor UI / browser capture"]
    Capture["Optional Windows CaptureBridge"]
    Gateway["FastAPI gateway"]
    YOLO["YOLO26 detector"]
    Tracker["TrackTrack + CNN-ReID"]
    Qwen["Asynchronous Qwen3-VL worker"]
    API["ASP.NET Core API"]
    MySQL[("MySQL")]
    MinIO[("MinIO")]

    Browser -->|Latest frame| Gateway
    Capture -->|Host MJPEG| Gateway
    Gateway -->|Frame| YOLO
    YOLO -->|Detections| Gateway
    Gateway -->|Frame and detections| Tracker
    Tracker -->|Raw and canonical IDs| Gateway
    Gateway -->|Selected track evidence| Qwen
    Qwen -->|Semantic result| Gateway
    Gateway -->|Boxes, labels and telemetry| Browser
    Browser -->|Manual save| API
    API --> MySQL
    API --> MinIO
```

- **Capture.** The operator can use uploaded video or share an extended display via the browser. The optional [Windows CaptureBridge](services/capture-bridge/README.md) supports native capture sources.
- **Latest-frame low-latency realtime.** The browser keeps one inference request in flight and selects the newest available frame when ready for the next request. Capture FPS, processed FPS, request latency, frame age, and dropped frames help diagnose bottlenecks. Processing throughput depends on the hardware, resolution, scene, and selected profile.
- **Identity continuity.** The tracker returns a raw tracker ID and a session-local canonical ID. The identity resolver can reattach a short-lived track gap when motion, class, size, and ambiguity checks pass. Accepted semantic labels follow the canonical ID.
- **Asynchronous labels.** The gateway returns tracked boxes while the semantic worker processes selected evidence. Qwen can refine vehicle type and color, and labels can remain pending or unknown when evidence is insufficient or the worker falls behind.

See [system architecture](docs/architecture/SYSTEM_ARCHITECTURE.md), [data flow and latency](docs/architecture/DATAFLOW_AND_LATENCY.md), and [Tracking and VLM core](docs/architecture/TRACKING_AND_VLM_CORE.md).

## Profiles and benchmarks

| Profile | Configuration |
| --- | --- |
| [Personal demo](packages/tracking/configs/tasks/traffic_demo_realtime.yaml) | Default task in personal Compose. YOLO26s at 768 px, TrackTrack CNN-ReID, class stabilization, and canonical IDs. |
| [Lighter realtime task](packages/tracking/configs/tasks/traffic_realtime.yaml) | YOLO26n at 640 px. Set `VLM_PROFILE=traffic_realtime.yaml` and provision its detector checkpoint. |
| [Offline quality benchmark](packages/tracking/configs/tasks/traffic_vehicles_yolo26s_quality_benchmark.yaml) | Reproducible quality evaluation configuration for the detector and tracker. |

Select `vlm_qwen2b` for Qwen3-VL-2B in FP16, `vlm_qwen4b` for Qwen3-VL-4B in 8-bit, or `vlm_yolo26_only` for detection and tracking without deep semantic generation.

| Evaluation | Scope | Result |
| --- | --- | --- |
| YOLO26s + TrackTrack CNN-ReID | One 750-frame UA-DETRAC sequence, RTX 4060 Laptop GPU (8 GiB) | HOTA **87.605**, IDF1 **96.399**, **0** ID switches, **14.16 processing FPS** |
| LocateAnything-3B → Qwen3-VL-4B | Offline parent-class evaluation on 8 ground-truth vehicle tracks | **87.5% accuracy**, **85.45% Macro-F1** |

The tracking FPS includes rendering and writing the output video. The semantic evaluation runs separately. These measurements cover the benchmark scope above. Live browser throughput, subtype accuracy, and color accuracy still need their own measured evaluation. [Benchmark report](packages/tracking/docs/benchmarks/traffic_quality/traffic_quality_report.md) · [Raw metrics](packages/tracking/docs/benchmarks/traffic_quality/traffic_quality_summary.json)

## Quick start on Windows

### Run the published inference stack

Use Docker Desktop in Linux-container mode with Docker Compose and NVIDIA GPU access. The default deployment assigns YOLO and Qwen to CUDA and runs tracking on the CPU. The split images share a CUDA base, so allow disk space for the image layers and the separate model cache.

From PowerShell:

```powershell
git clone https://github.com/hieulenho/app-vlm-personal.git
Set-Location app-vlm-personal

New-Item -ItemType Directory -Force models/yolo, models/hub | Out-Null
$env:YOLO_MODELS_DIR = (Resolve-Path models/yolo).Path
$env:VLM_MODEL_CACHE = (Resolve-Path models/hub).Path
$env:INFERENCE_PORT = '8000'
```

Provision `yolo26s.pt` and `yolo26n-cls.pt` in `models/yolo` for the default demo. Place the Hugging Face cache for the Qwen variant you plan to use in `models/hub`. Use the Hugging Face cache directory structure so the service can resolve `Qwen/Qwen3-VL-2B-Instruct` or `Qwen/Qwen3-VL-4B-Instruct`. The published stack mounts the model directories read-only.

```powershell
docker compose -f deploy/docker-compose.yml config --quiet
docker compose -f deploy/docker-compose.yml up -d
docker compose -f deploy/docker-compose.yml ps
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
```

This starts the gateway, YOLO, tracker, and Qwen. FastAPI documentation is available at `http://127.0.0.1:8000/docs`. If startup stalls, inspect `docker compose -f deploy/docker-compose.yml logs --tail 100` for missing checkpoints or GPU errors. The health response checks API availability. Exercise a semantic request to verify Qwen actually loads its checkpoint.

### Build and iterate on inference services

The standalone development file defines builds from the monorepo root and adds a model initializer. It does not publish a host port. Docker Compose rejects merging it with the published file because both define GPU reservations. Use each file separately.

```powershell
docker compose -f deploy/docker-compose.dev.yml config --quiet
docker compose -f deploy/docker-compose.dev.yml up -d --build
```

The initializer can fetch models into the repository's ignored `models/` directories. If the cache is already provisioned, set `SKIP_VLM_DOWNLOAD=1` to skip the Qwen download check. For host access, add a loopback port mapping for the gateway in a local override. The build uses the base images declared by the [inference Dockerfiles](services/inference-api/).

### Run the operator UI and persistence

The published inference stack exposes the gateway on port **8000**. For UI development, run the Blazor project with the .NET 9 SDK and its [launch profile](apps/web/ObjectDetection/Properties/launchSettings.json). Its [app settings](apps/web/ObjectDetection/wwwroot/appsettings.json) point to the gateway at `http://localhost:8000` and the ASP.NET API at `https://localhost:5021`. Configure MySQL and MinIO for persistence features.

The [Windows deployment example](deploy/compose.windows.yml) exposes a containerized frontend at **18080** and uses the older image names by default. The [Jetson deployment example](deploy/compose.jetson.yml) has its own image and hardware requirements. The personal Docker release below covers inference services.

In the running UI, choose **Màn hình mở rộng (máy phát triển)** and select the secondary monitor in the browser prompt. Keep the app on the primary display to avoid capturing its own output. [Extended-display runbook](docs/runbooks/EXTENDED_DISPLAY_CAPTURE.md)

## Published Docker images

The following personal Docker Hub images have a verified `v2026.11.30` tag. The inference Compose file uses the `latest` tags by default. To pin a deployment, set `VLM_GATEWAY_IMAGE`, `VLM_YOLO_IMAGE`, `VLM_TRACKING_IMAGE`, and `VLM_QWEN_IMAGE` to the corresponding release tags.

| Image | Role |
| --- | --- |
| [`hieulenho/app-vlm-split-base`](https://hub.docker.com/r/hieulenho/app-vlm-split-base) | Shared CUDA and tracking dependencies |
| [`hieulenho/app-vlm-gateway`](https://hub.docker.com/r/hieulenho/app-vlm-gateway) | FastAPI gateway and session orchestration |
| [`hieulenho/app-vlm-yolo`](https://hub.docker.com/r/hieulenho/app-vlm-yolo) | YOLO26 detector service |
| [`hieulenho/app-vlm-tracking`](https://hub.docker.com/r/hieulenho/app-vlm-tracking) | Tracker and canonical identities |
| [`hieulenho/app-vlm-qwen`](https://hub.docker.com/r/hieulenho/app-vlm-qwen) | Qwen semantic worker |

The .NET API and frontend are available as source with Dockerfiles. Their personal `v2026.11.30` tags are unavailable. [Docker release runbook](docs/runbooks/DOCKER_AND_RELEASE.md)

## Development and verification

| Path | Purpose |
| --- | --- |
| [`packages/tracking/`](packages/tracking/) | Tracking algorithms, task configs, semantic research, benchmarks, and regression tests |
| [`services/inference-api/`](services/inference-api/) | Gateway and split YOLO, tracking, and Qwen services |
| [`services/capture-bridge/`](services/capture-bridge/) | Optional Windows capture bridge |
| [`apps/web/`](apps/web/) | Blazor operator UI and ASP.NET Core persistence API |
| [`deploy/`](deploy/) | Compose configurations and installation scripts |
| [`tools/`](tools/) | Video smoke tests and utilities |

Use Python 3.12 for Python checks, Node.js for the browser contract check, and the .NET 9 SDK for a local solution build. The Tracking suite uses the semantic extra for tests that import Transformers.

```powershell
python -m pip install -e 'packages/tracking[semantic]' -r services/inference-api/requirements.txt pytest
python -m unittest discover -s services/inference-api/tests -p 'test_*.py'
python -m pytest -q packages/tracking/tests
node services/inference-api/tests/test_capture_browser.cjs
dotnet build apps/web/ObjectDetection.sln --configuration Release
```

With the gateway running and a local traffic clip available:

```powershell
python tools/smoke_test_traffic.py 'path/to/traffic.mp4' 'http://127.0.0.1:8000'
```

This smoke test submits up to 30 frames and reports processing FPS, track IDs, and semantic status. The browser capture contract, .NET build, and Compose validation passed in CI. The full Python job is still failing in the recorded run. [Recorded CI run](https://github.com/hieulenho/app-vlm-personal/actions/runs/46432819329) · [Latest CI runs](https://github.com/hieulenho/app-vlm-personal/actions)

Model weights, datasets, credentials, and runtime outputs are provisioned separately from source. For Tracking-specific commands and evaluation, see the [Tracking usage guide](packages/tracking/docs/USAGE.md) and [benchmark guide](packages/tracking/docs/BENCHMARKS.md).
