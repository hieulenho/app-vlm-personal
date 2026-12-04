# Local Windows Realtime Demo Audit

**Audit baseline:** `origin/main` at `0093c2ec8d2de129090f10d3a7b2932d3f6fdfb7`  
**Branch:** `local/realtime-demo-windows`  
**Date:** 2026-12-04

## Current compose entry points

- `deploy/docker-compose.yml` starts four published split inference services:
  `vlm-inference-api`, `vlm-yolo`, `vlm-tracking`, and `vlm-qwen`. It publishes the
  gateway on `127.0.0.1:8000`, reserves NVIDIA GPU for YOLO and Qwen, and mounts model
  directories read-only. It has no web frontend, model initializer, or persistence
  containers; its default image references are mutable `latest` tags.
- `deploy/docker-compose.dev.yml` adds a one-shot `model-init` and builds the four
  inference images, but does not publish the gateway port and its thin Dockerfiles can
  resolve a remote base image instead of the locally built split base.
- `deploy/compose.windows.yml` adds `model-init`, the four split services, a legacy
  `vlm-dotnet-api`, and `vlm-frontend` on port 18080. MySQL/MinIO are external, and the
  image defaults are legacy mutable date tags. It is not a minimal local profile.
- MySQL, MinIO, and Qdrant are not required by the core split realtime path and must stay
  optional in the new local profile. Memory is opt-in through `VLM_MEMORY_ENABLED`.

## Model/GPU requirements

The intended Windows demo profile is `packages/tracking/configs/tasks/traffic_demo_realtime.yaml`:

- YOLO detector checkpoint: `yolo26s.pt`;
- TrackTrack CNN/ReID checkpoint: `yolo26n-cls.pt` from the ReID tracker config;
- Qwen default: `Qwen/Qwen3-VL-2B-Instruct` for the laptop profile, with 4B/8-bit opt-in;
- YOLO and Qwen require Docker NVIDIA GPU access; tracking can run on CPU.

The existing `model_init.py` defaults can select the wrong YOLO assets or both Qwen model
variants. The new local initializer must derive the selected profile assets and reuse a
named cache without downloading on every startup.

## Browser screen-share path

The existing operator path is:

```text
navigator.mediaDevices.getDisplayMedia()
  -> video element/canvas in apps/web/ObjectDetection/wwwroot/index.html
  -> JPEG FormData POST /api/v1/detect
  -> inference gateway
  -> vlm-yolo /v1/detect
  -> vlm-tracking /v1/track
  -> bounded evidence selection
  -> asynchronous vlm-qwen /v1/label
  -> late semantic merge by canonical/session generation
  -> Blazor Home.razor overlay and telemetry
```

The browser already has one in-flight guard and generation checks, but the request loop
has lifecycle gaps: missing `stopCamera`, leaked requestAnimationFrame callbacks after
restart, unused max-width downscaling, no per-request timeout, and weak handling of
non-2xx responses. The UI currently displays only a subset of worker/timing fields.

## Identity and semantic flow

- `raw_track_id` is created by the tracker and is transient.
- `canonical_track_id` is session-scoped and projected by the gateway/identity resolver.
- `persistent_object_id` is nullable and must not be synthesized from a track or frame.
- `SplitVlmRealtimeEngine` caches semantic work by canonical ID and fences callbacks with
  generation/session/label revision, but reset currently risks retaining old tracker
  sessions and several gateway maps are unbounded.
- `IdentityResolver` currently uses motion/box/class signals; ReID is provided by the
  TrackTrack adapter. The local demo must keep class matching conservative and must not
  link across sessions.
- Qwen output is candidate/accepted-compatible semantic evidence, not human verification.
  Parent class, subtype, color, confidence, uncertainty, evidence refs, taxonomy/prompt
  version, and stale guards must remain in the response.

## Readiness and failure points

- Detector `/ready` loads YOLO synchronously and can exceed the gateway's short probe
  timeout on cold start.
- Tracker `/ready` is currently static and does not validate ReID/config readiness.
- Semantic `/ready` can say ready before Qwen is loaded; Qwen must be optional/degraded for
  core local tracking and must never block detector/tracker.
- Gateway `/api/v1/ready` is the core readiness contract: detector/tracker unavailable
  must fail readiness; semantic unavailable may be HTTP 200 degraded.
- Existing gateway and service paths contain synchronous work in async handlers; local
  hardening must move frame work/probes off the event loop where needed.
- `VLM_LATEST_FRAME` is configured but not a complete server-side queue contract; browser
  latest-frame replacement and bounded gateway state are required.

## Paths, ports, and cache risks

- Container-to-container URLs must use service names (`vlm-yolo`, `vlm-tracking`,
  `vlm-qwen`), never `localhost`.
- Existing compose relative bind paths are resolved relative to the compose file's
  `deploy/` directory and can miss repository model files on a fresh clone.
- The new profile will use named model/runtime volumes plus explicit environment variables:
  `VLM_MODEL_CACHE`, `YOLO_MODELS_DIR`, `VLM_RUNTIME_DIR`, `INFERENCE_PORT`, and `WEB_PORT`.
- The browser UI should be same-origin through the local Nginx frontend to avoid the
  existing HTTP/HTTPS CORS mismatch. .NET catalog persistence remains optional and is not
  part of the core demo.

## Memory/RAG/decision defaults

The local demo explicitly sets `VLM_MEMORY_ENABLED=false` and
`VLM_LOCATEANYTHING_ENABLED=false`. It does not add RAG, Decision Model, or continual
learning. Existing optional runtime boundaries remain out of the default request path.

## Current acceptance boundary

This audit is code/config evidence only. The current host has `nvidia-smi` but no Docker
CLI and no .NET SDK in the audit environment. Therefore live Docker startup, model cache
reuse, GPU inference, screen-share behavior, 15-minute soak, latency, OOM, and real ID
continuity remain `DOCKER_REQUIRED`/`HARDWARE_REQUIRED` until run on a Windows laptop with
Docker Desktop Linux containers, the NVIDIA runtime, and the actual model cache.
