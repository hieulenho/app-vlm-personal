"""Private asynchronous-friendly Qwen semantic labeling service."""

from __future__ import annotations

import atexit
import json
import os
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException

from .contracts import SCHEMA_VERSION, decode_frame
from .runtime import tracking_root
from .inference_config import profile_for_request
from .qwen_backend import QwenBackend
from .qwen_provider import QwenProvider
from .internal_auth import InternalAuthMiddleware
from football_tracking.semantic import HybridVlmPolicy, SemanticProviderRequest
from football_tracking.semantic.provider import LocateAnythingBoundaryProvider, MockSemanticProvider, ProviderRegistry
from football_tracking.semantic.router import HybridSemanticRouter

app = FastAPI(title="VLM Qwen semantic service", version="1.0")
app.add_middleware(InternalAuthMiddleware)
_backend = QwenBackend()
_lock = threading.RLock()
_policy = HybridVlmPolicy.from_task({}, environ=os.environ)
_registry = ProviderRegistry()
_qwen_provider = QwenProvider(_backend)
_registry.register(_qwen_provider)
_locate_provider = LocateAnythingBoundaryProvider(_policy)
_registry.register(_locate_provider)
if _policy.allow_mock_provider:
    _registry.register(MockSemanticProvider())
_router = None


def _ensure_session(profile):
    """Prepare the selected backend behind one service-owned seam."""
    _backend.prepare(profile)
    return _backend


def _task_payload() -> dict[str, Any]:
    import yaml

    root = tracking_root()
    path = root / "configs" / "tasks" / os.environ.get("VLM_PROFILE", "traffic_realtime.yaml")
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return dict(raw.get("semantic") or {})


def _prompt(task: dict[str, Any], base_class: str) -> str:
    from integration.compact_labels import _label_prompt

    return _label_prompt(task, base_class)


def _choices(task: dict[str, Any]) -> dict[str, list[str]]:
    bases = list(task.get("allowed_labels") or []) + ["unknown"]
    subtypes = [label for labels in (task.get("fine_label_taxonomy") or {}).values() for label in labels]
    colors = [
        "black", "white", "gray", "silver", "red", "blue", "green", "yellow",
        "orange", "brown", "beige", "maroon", "purple", "pink", "gold", "unknown",
    ]
    return {
        "bases": list(dict.fromkeys(bases)),
        "subtypes": list(dict.fromkeys(subtypes + ["unknown"])),
        "colors": list(dict.fromkeys(colors)),
    }


def _provenance(job: dict[str, Any], model_id: str, *, timestamp: str | None = None) -> dict[str, Any]:
    return {
        "provider": "qwen",
        "model_id": model_id,
        "model_version": os.environ.get("VLM_MODEL_VERSION", model_id),
        "taxonomy_version": str(job.get("taxonomy_version", "traffic.v1")),
        "prompt_version": str(job.get("prompt_version", "compact.v1")),
        "evidence_refs": list(job.get("evidence_refs") or [f"{job.get('session_id', 'default')}:{job['track_id']}:{job['frame_index']}"]),
        "timestamp": timestamp or time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime()),
    }


def _unknown_result(job: dict[str, Any], model_id: str, reason: str) -> dict[str, Any]:
    """Return a safe no-label result when Qwen output is not parseable.

    A malformed model answer must not turn an otherwise healthy realtime stream
    into a failed request or get interpreted as a real object label. The track
    is cached as unknown for this evidence revision, so the gateway can continue
    processing later tracks without retrying the same malformed answer forever.
    """
    return {
        "track_id": int(job["track_id"]),
        "frame_id": int(job["frame_index"]),
        "label_revision": int(job.get("label_revision", 1)),
        "accepted": False,
        "class_label": "unknown",
        "fine_label": "unknown",
        "fine_accepted": False,
        "attributes": {},
        "confidence": 0.0,
        "fine_confidence": 0.0,
        "evidence_frames": job.get("evidence_frames") or [int(job["frame_index"])],
        "status": "unknown",
        "semantic_status": "unknown",
        "uncertainty": 1.0,
        "parse_error": reason[:256],
        "model_id": model_id,
        "session_id": str(job.get("session_id", "default")),
        "canonical_track_id": str(job.get("canonical_track_id", f"{job.get('session_id', 'default')}:t{job['track_id']}")),
        "provenance": _provenance(job, model_id),
    }


def _parse_result(raw: dict[str, Any], job: dict[str, Any], task: dict[str, Any], model_id: str) -> dict[str, Any]:
    from integration.compact_labels import expand_answers

    expanded = expand_answers({"batches": [raw]}, [job])["batches"][0]
    payload = json.loads(expanded["answer"])
    row = dict((payload.get("track_predictions") or [{}])[0])
    base = str(row.get("class_label", "unknown"))
    fine = str(row.get("fine_label", "unknown"))
    confidence = float(row.get("confidence", 0.0))
    fine_confidence = float(row.get("fine_confidence", 0.0))
    unknown_threshold = float(task.get("unknown_threshold", 0.75))
    fine_threshold = float(task.get("fine_unknown_threshold", 0.72))
    accepted = base.casefold() != "unknown" and confidence >= unknown_threshold
    fine_accepted = accepted and fine.casefold() not in {"", "unknown", "object"} and fine_confidence >= fine_threshold
    return {
        "track_id": int(job["track_id"]),
        "frame_id": int(job["frame_index"]),
        "label_revision": int(job.get("label_revision", 1)),
        "accepted": accepted,
        "class_label": base if accepted else "unknown",
        "fine_label": fine if fine_accepted else "unknown",
        "fine_accepted": fine_accepted,
        "attributes": dict(row.get("attributes") or {}),
        "confidence": confidence,
        "fine_confidence": fine_confidence,
        "evidence_frames": job.get("evidence_frames") or [int(job["frame_index"])],
        "status": "verified" if accepted and (job.get("evidence_refs") or job.get("evidence_frames")) else "candidate" if confidence >= unknown_threshold - 0.25 else "unknown",
        "semantic_status": "verified" if accepted and (job.get("evidence_refs") or job.get("evidence_frames")) else "candidate" if confidence >= unknown_threshold - 0.25 else "unknown",
        "uncertainty": round(max(0.0, 1.0 - confidence), 4),
        "model_id": model_id,
        "session_id": str(job.get("session_id", "default")),
        "canonical_track_id": str(job.get("canonical_track_id", f"{job.get('session_id', 'default')}:t{job['track_id']}")),
        "provenance": _provenance(job, model_id),
    }


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "healthy", "service": "qwen", "schema_version": SCHEMA_VERSION, "providers": list(_registry.providers)}


@app.get("/ready")
def ready() -> dict[str, Any]:
    # Health probes must never evict the selected model or wait behind generation.
    providers = _registry.health_snapshot()
    model_loaded = _backend.model_loaded
    status = "ready" if model_loaded or any(bool(row.get("healthy")) for row in providers.values() if isinstance(row, dict)) else "degraded"
    return {"status": status, "service": "qwen", "schema_version": SCHEMA_VERSION,
            "model_loaded": model_loaded, "providers": providers,
            "primary_provider": _policy.primary_provider, "resource_controls": {"max_vram_mb": _policy.max_vram_mb, "allow_gpu_coresidency": _policy.allow_gpu_coresidency}}


@app.get("/v1/providers")
def providers() -> dict[str, Any]:
    return {"schema_version": SCHEMA_VERSION, "providers": _registry.health_snapshot(), "policy": _policy.to_dict()}

@app.post("/v1/label")
def label(payload: dict[str, Any]) -> dict[str, Any]:
    received = time.time()
    router = globals().get("_router")
    if router is not None:
        request = SemanticProviderRequest.from_wire_payload(payload)
        return router.execute(request).to_service_wire_dict(SCHEMA_VERSION)
    temporary: Path | None = None
    try:
        task = dict(payload.get("semantic_task") or _task_payload())
        profile = profile_for_request(payload)
        model_id = profile.model_id
        image = decode_frame(str(payload["image"]))
        output_dir = Path(os.environ.get("SPLIT_RUNTIME_DIR", "/app/data/split-runtime")) / "qwen" / "requests"
        output_dir.mkdir(parents=True, exist_ok=True)
        temporary = output_dir / f"{uuid.uuid4().hex}.jpg"
        import cv2

        if not cv2.imwrite(str(temporary), image):
            raise ValueError("Could not write Qwen evidence image")
        job = {
            "batch_id": f"track_{payload['track_id']}_{payload['frame_id']}",
            "track_id": int(payload["track_id"]),
            "frame_index": int(payload["frame_id"]),
            "label_revision": int(payload.get("label_revision", 1)),
            "evidence_frame_indices": payload.get("evidence_frames") or [int(payload["frame_id"])],
            "evidence_frames": payload.get("evidence_frames") or [int(payload["frame_id"])],
            "evidence_refs": payload.get("evidence_refs") or [f"{payload.get('session_id', 'default')}:{payload['track_id']}:{payload['frame_id']}"],
            "session_id": str(payload.get("session_id", "default")),
            "canonical_track_id": str(payload.get("canonical_track_id", f"{payload.get('session_id', 'default')}:t{payload['track_id']}")),
            "taxonomy_version": str(payload.get("taxonomy_version", "traffic.v1")),
            "prompt_version": str(payload.get("prompt_version", "compact.v1")),
            "image_paths": [str(temporary)],
            "image_labels": [f"Tracked object {payload.get('track_id')} evidence."],
            "detector_class_name": str(payload.get("base_class", "object")),
            "label_choices": _choices(task),
            "semantic_task": task,
            "prompt": _prompt(task, str(payload.get("base_class", "object"))),
        }
        with _lock:
            acquired = time.time()
            session = _ensure_session(profile)
            loaded = time.time()
            raw = session.run(job)
            inferred = time.time()
            try:
                result = _parse_result(raw, job, task, model_id)
            except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
                # A malformed compact answer is a model-quality miss, not a
                # transport failure. Preserve the track and continue the
                # realtime stream with an explicit unknown label.
                result = _unknown_result(job, model_id, str(exc))
        result["timing"] = {"service_received": received, "lock_acquired": acquired, "model_loaded": loaded, "inference_done": inferred, "queue_ms": (acquired-received)*1000, "load_ms": (loaded-acquired)*1000, "inference_ms": (inferred-loaded)*1000}
        return {"schema_version": SCHEMA_VERSION, "quantization": profile.quantization, **result}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


atexit.register(_backend.close)
