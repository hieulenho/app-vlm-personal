# Phase 10 Audit: Deployment, Security, and Reliability

## Baseline

- Branch: `phase-10/deployment-security-reliability`
- Base commit: `b901e41c94750fd30f2084479aae94e0b53bb18c`
- Base source: Phase 9 PR #9 merged into `main`; post-merge CI run `47178528102` completed successfully.
- Working tree: clean before Phase 10 changes.
- Existing stashes preserved:
  - `stash@{0}`: pre-Phase-2 local README
  - `stash@{1}`: pre-Phase-1 local UI/capture work
- Compose files audited: `docker-compose.yml`, `docker-compose.dev.yml`, `compose.windows.yml`, `compose.jetson.yml`.

## Deployment topology and profile status

- No Compose `profiles` currently exist. Four files represent divergent personal/dev/Windows/Jetson topologies rather than one explicit inference-only/full/development/benchmark/test profile model.
- Inference-only split services are intended to be gateway, detector, tracker, and optional semantic, but current `depends_on` can require unhealthy Qwen and prevent the gateway from starting, violating semantic-degraded tracking availability.
- Development local-base wiring, model volumes, ports, and project names drift; Windows/Jetson rely on external MySQL/MinIO variables and have legacy image defaults. CI validates only base `deploy/docker-compose.yml`.
- Current bind defaults are mostly loopback except Jetson's `0.0.0.0`; internal worker ports are intended to remain private.

## Pinning and supply chain status

- Release compose and Dockerfiles use mutable `:latest` or mutable base tags; no release digest manifest exists.
- Python service requirements use open lower bounds; inference Docker install does not consistently apply the tracking constraints file; Git/package and NuGet lock/audit coverage is incomplete.
- `model_init.py` downloads YOLO without SHA-256 verification and Hugging Face snapshots without pinned revision/all-shard integrity checks. Model profiles/checkpoint names differ across task YAML/Jetson/model-init paths.
- Existing checkpoint helpers and capture-bridge SHA verification are reusable, but production release pinning is not implemented.
- License governance exists for selected VLM providers but is incomplete for Ultralytics/YOLO, packages, datasets, and all artifacts.

## Health/readiness/warm-up status

- Gateway `/api/v1/health` is liveness-like; Phase 9 `/api/v1/ready` exists but has synchronous sequential dependency calls, incorrect core-down HTTP semantics, and semantic/dependency state needs explicit warm-up interpretation.
- Detector `/ready` can synchronously load models and lacks lock-protected load/dummy warm-up; tracker readiness is mostly static; semantic readiness is intentionally non-blocking but has no explicit cold/loading/error lifecycle.
- Compose/Docker healthchecks are incomplete for web/.NET and gateway readiness; no unified model-ready/warm-up report exists.

## Reliability status

- Semantic/memory/decision queues are bounded in some components, but gateway track/history/thumbnail/semantic caches and tracker sessions are unbounded; evidence expiration is not consistently invoked; dedup sets and Qwen cache files can grow.
- Reset/session lifecycle leaks old tracker sessions; gateway reset/network I/O/lock boundaries and frame/callback mutations need synchronization hardening. No FastAPI lifespan cleanup covers all engines/capture/workers.
- Provider/storage failures should degrade tracking, but Compose Qwen dependency and stale packaging can make the service unavailable at startup. Restart policies, resource/log/shm controls, and session TTL are incomplete.
- No production backup/restore, retention/purge, reconciliation, canary, rollback drill, or verified release pointer workflow exists.

## Security status

- Phase 9 API auth is optional; required mode previously had a missing-key fail-open edge, internal token is sent but private services do not yet verify it, and CORS/legacy .NET auth/media remain production debt.
- Stream/capture URLs, uploads, frame/video sizes, filenames, error responses, and TensorRT request paths need bounded validation and SSRF/path/error redaction.
- Legacy MinIO catalog applies public-read policy and unauthenticated proxy behavior; Phase 6 evidence must remain private and separate.
- Compose lacks consistent secret placeholder wiring, network segmentation, non-root/read-only/capability hardening, and log rotation. No real secrets/artifacts are tracked.

## Platform risks

- Windows Docker Desktop: mutable image/base drift, host capture bridge assumptions, path/volume differences, and installer/env key mismatch.
- Linux: `host.docker.internal` requires explicit host-gateway mapping, model-init root ownership can break UID 10001 services, and relative volume paths differ by compose directory.
- Jetson: ARM64/L4T compatibility is not proven by x86 CUDA images, TensorRT engine references are hardware-specific, model/init requirements are incomplete, default LAN bind is broad, and unified memory lacks resource guardrails.

## Phase 10 classification

| Capability | Classification |
|---|---|
| Base liveness/partial readiness | implemented/compatibility |
| Full profile topology | production-pending |
| Immutable release image/model manifest | implemented as metadata in this phase |
| Real SBOM/license scanner | production-pending or `DATA_REQUIRED` if tool absent |
| CPU/mock deployment tests | test/benchmark-only |
| GPU/Jetson resource measurements | `DATA_REQUIRED` without target hardware |
| Backup/restore production stores | production-pending; mock/dry-run coverage |
| Canary/rollback rehearsal | offline/mock or staging-only |
| Realtime tracking under semantic/storage failure | required invariant and regression-tested |

## Non-negotiable invariants

1. No `latest` in release profiles; immutable tag/digest and model/config/dependency hashes are required.
2. Liveness never loads models; core readiness failure is explicit while semantic degradation does not block detection/tracking.
3. Queues, retries, sessions, caches, temp files, and workers are bounded/cleaned; shutdown/restart is idempotent.
4. Auth/CORS/internal service token/upload/SSRF/media/error/log paths fail safely; private evidence never becomes public.
5. Backups are hashed and restore/reconciliation is dry-run verifiable; rollback preserves old artifacts and current deployment on failure.
6. Missing hardware/telemetry/license approval is `DATA_REQUIRED`/`LICENSE_REVIEW_REQUIRED`, never fabricated success.
