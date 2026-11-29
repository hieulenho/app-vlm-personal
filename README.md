# APP VLM Personal

Personal development-laptop traffic VLM application. It combines YOLO26 detection, TrackTrack/ReID tracking, conservative canonical identity reattachment, asynchronous Qwen-VL semantic labels, and a Blazor operator UI.

## Runtime architecture

```mermaid
flowchart LR
  Screen[Extended display / video] --> Browser[getDisplayMedia latest-frame client]
  Browser --> Gateway[Inference gateway]
  Gateway --> YOLO[YOLO service]
  Gateway --> Tracker[TrackTrack + ReID service]
  Gateway --> Qwen[Qwen-VL async semantic service]
  Gateway --> UI[Blazor UI]
  Gateway --> Persist[.NET API -> MySQL + MinIO]
```

The personal mode is **latest-frame low-latency**: a busy inference cycle never accumulates an unbounded queue of old frames. Effective FPS depends on hardware, resolution, scene density and model selection; the UI exposes telemetry instead of promising a fixed 30/60 FPS.

## Source layout

- `packages/tracking`: canonical tracking core, configs, tests and benchmarks.
- `services/inference-api`: FastAPI gateway and split YOLO/tracker/Qwen services.
- `services/capture-bridge`: optional native Windows DirectShow/desktop bridge.
- `apps/web`: Blazor frontend and .NET persistence API.
- `deploy`: personal Docker Compose files.
- `docs`: architecture and runbooks.

## Development quick start

1. Install Python 3.12, Docker Desktop and .NET 9 SDK.
2. Provision model weights into ignored `models/yolo` and `models/hub`.
3. Run the dev Compose stack from `deploy/docker-compose.dev.yml`.
4. Open `http://localhost:18080`, choose **Màn hình mở rộng (máy phát triển)**, then select the secondary monitor in the browser permission dialog.
5. Keep the app window on the primary monitor to avoid a hall-of-mirrors loop.

See `docs/runbooks/DEV_LAPTOP_SETUP.md` and `docs/runbooks/EXTENDED_DISPLAY_CAPTURE.md`.
