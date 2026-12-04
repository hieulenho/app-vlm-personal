# Local Demo Scope and Status

## Included

- Windows Docker Desktop Linux-container topology;
- browser screen sharing via `getDisplayMedia`;
- YOLO detection, TrackTrack/ReID tracking, session-scoped identity, evidence selection;
- optional asynchronous Qwen 2B/4B semantic refinement;
- bounded frame/request lifecycle, timeout/stale generation guards, and diagnostics;
- optional persistence services excluded from default startup.

## Excluded

RAG, Qdrant/MinIO/MySQL persistence, Decision Model, continual learning, auto-human
verification, cross-session auto-linking, production release, and real-world quality or
performance claims.

## Current evidence boundary

The repository provides offline tests and static contracts. Docker Desktop, model cache,
NVIDIA container runtime, and a real 15-minute laptop screen-share run are not available
in this development environment. Therefore live startup and realtime acceptance remain
`DOCKER_REQUIRED`/`HARDWARE_REQUIRED` until run on the target Windows laptop.
