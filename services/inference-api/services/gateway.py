"""Compatibility facade for the independent YOLO, tracker, and Qwen services."""

from __future__ import annotations

import os
import time
from concurrent.futures import Future, ThreadPoolExecutor
import threading
from time import perf_counter
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from .contracts import SCHEMA_VERSION, encode_frame, semantic_update_is_newer
from football_tracking.evidence import EvidenceHistory, EvidencePolicy
from .compat_adapter import adapt_frame_result, adapt_track_row
from .display import crop_thumbnail, display_fields
from .split_client import SplitServiceError, get_json, post_json


def representative_crop(image, bbox, frame_id, previous):
    """Sample early candidates; replace only on a material sharpness/size gain."""
    import cv2
    previous = previous or {}
    best = previous.get('image_data', '')
    score = previous.get('thumbnail_score', 0.0)
    chosen = previous.get('thumbnail_frame', 0)
    age = frame_id - previous.get('first_seen_frame', frame_id)
    if best and (age > 24 or frame_id - chosen < 3):
        return best, score, chosen
    h, w = image.shape[:2]
    x1, y1, x2, y2 = bbox
    crop = image[max(0,y1):min(h,y2), max(0,x1):min(w,x2)]
    if not crop.size:
        return best, score, chosen
    small = cv2.resize(crop, (48,48), interpolation=cv2.INTER_AREA)
    sharpness = cv2.Laplacian(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), cv2.CV_32F).var()
    candidate = min(128, min(crop.shape[:2])) * (1 + np.log1p(sharpness))
    if not best or candidate > score * 1.35:
        thumb = crop_thumbnail(image, bbox)
        if thumb: return thumb, float(candidate), frame_id
    return best, score, chosen

def annotate_frame(image: np.ndarray, detections: list[dict[str, Any]]) -> np.ndarray:
    """Draw split-service detections without loading a detector model in the gateway."""
    import cv2

    output = image.copy()
    for item in detections:
        bbox = item.get("bbox") or item.get("bbox_xyxy")
        if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
            continue
        x1, y1, x2, y2 = [int(round(float(value))) for value in bbox]
        color = (0, 220, 90) if item.get("semantic_status") == "accepted" else (0, 180, 255)
        cv2.rectangle(output, (x1, y1), (x2, y2), color, 2)
        label = str(item.get("class_name") or item.get("base_class") or "object")
        cv2.putText(output, label, (x1, max(18, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)
    return output


class SplitYoloDetector:
    """Legacy YOLO detector facade backed by the private YOLO service."""

    def __init__(self, model_name: str, use_gpu: bool = True, use_tensorrt: bool = False) -> None:
        self.model_name = model_name
        self.use_gpu = use_gpu
        self.use_tensorrt = use_tensorrt
        self.detector_url = os.environ.get("SPLIT_DETECTOR_URL", "http://vlm-yolo:8001").rstrip("/")

    def detect_objects(self, image: np.ndarray) -> list[dict[str, Any]]:
        payload = post_json(
            f"{self.detector_url}/v1/detect",
            {
                "schema_version": SCHEMA_VERSION,
                "session_id": "legacy-yolo",
                "frame_id": 0,
                "model": self.model_name,
                "use_gpu": self.use_gpu,
                "use_tensorrt": self.use_tensorrt,
                "image": encode_frame(image),
            },
            float(os.environ.get("SPLIT_DETECTOR_TIMEOUT", "30")),
        )
        return [
            {
                "bbox": [int(round(value)) for value in row["bbox_xyxy"]],
                "confidence": float(row.get("confidence", 0.0)),
                "class_id": int(row.get("class_id", 0)),
                "class_name": str(row.get("class_name", "object")),
            }
            for row in payload.get("detections", [])
        ]

    def draw_detections(self, image: np.ndarray, detections: list[dict[str, Any]]) -> np.ndarray:
        return annotate_frame(image, detections)


class SplitVlmRealtimeEngine:
    """Keep the legacy VLM engine contract while delegating model work over HTTP."""

    def __init__(self, model_variant: str = "vlm_qwen2b", prefer_gpu: bool = True, profile_name: str | None = None) -> None:
        self.model_variant = model_variant.lower()
        self.prefer_gpu = prefer_gpu
        self.profile_name = profile_name or os.environ.get("VLM_PROFILE", "traffic_realtime.yaml")
        self.session_id = f"gateway_{model_variant}_{os.getpid()}_{id(self)}"
        self.generation_id = 0
        self.detector_url = os.environ.get("SPLIT_DETECTOR_URL", "http://vlm-yolo:8001").rstrip("/")
        self.tracker_url = os.environ.get("SPLIT_TRACKER_URL", "http://vlm-tracking:8002").rstrip("/")
        self.semantic_url = os.environ.get("SPLIT_SEMANTIC_URL", "http://vlm-qwen:8003").rstrip("/")
        self.semantic_enabled = self.model_variant != "vlm_yolo26_only"
        self.frame_index = 0
        self.track_history: dict[int, dict[str, Any]] = {}
        self.semantic_cache: dict[str, dict[str, Any]] = {}
        self.pending: set[str] = set()
        self.semantic_attempts: dict[str, int] = {}
        self.first_seen: dict[int, int] = {}
        self.lock = threading.RLock()
        self.frame_lock = threading.Lock()
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="qwen-client")
        self.last_worker_error: str | None = None
        self.last_worker_status = "waiting"
        self.worker_model_id: str | None = None
        self.worker_quantization: str | None = None
        self.retry_after = 0.0
        self.generation = 0
        self._task = self._load_semantic_task()
        self.evidence_policy = EvidencePolicy.from_task(self._task, environ=os.environ)
        self.evidence_history = EvidenceHistory(self.evidence_policy)
        self.decision_runtime = None
        if os.environ.get("DECISION_MODE", "off").lower() in {"shadow", "enforce"}:
            try:
                from .decision_runtime import DecisionRuntime
                self.decision_runtime = DecisionRuntime(callback=self._decision_done)
            except Exception as exc:  # decision must remain a degraded optional dependency
                self.last_worker_error = f"decision disabled: {exc}"
        self.memory_runtime = None
        if os.environ.get("MEMORY_ENABLED", "false").lower() in {"1", "true", "yes"}:
            try:
                from .memory_runtime import MemoryRuntime
                self.memory_runtime = MemoryRuntime()
            except Exception as exc:  # memory must remain a degraded optional dependency
                self.last_worker_error = f"memory disabled: {exc}"

    def _load_semantic_task(self) -> dict[str, Any]:
        candidates = [
            Path(os.environ.get("FOOTBALL_TRACKING_ROOT", "")) / "configs" / "tasks" / self.profile_name,
            Path("/opt/tracking/configs/tasks") / self.profile_name,
        ]
        # The source-tree fallback is not present in split containers, where this
        # module resolves under /app/services and has fewer than four parents.
        runtime_file = Path(__file__).resolve()
        if len(runtime_file.parents) > 3:
            candidates.append(
                runtime_file.parents[3] / "packages" / "tracking" / "configs" / "tasks" / self.profile_name
            )
        for path in candidates:
            if path.is_file():
                raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
                return dict(raw.get("semantic") or {})
        return {"allowed_labels": ["pedestrian", "bicycle", "motorcycle", "car", "van", "bus", "truck", "unknown"]}

    def reset(self) -> None:
        with self.lock:
            decision_runtime = getattr(self, "decision_runtime", None)
            if decision_runtime is not None:
                decision_runtime.reset()
            self.generation += 1
            self.generation_id += 1
            self.session_id = f"gateway_{self.model_variant}_{os.getpid()}_{id(self)}_{self.generation_id}"
            self.executor.shutdown(wait=False, cancel_futures=True)
            self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="qwen-client")
            self.frame_index = 0
            self.track_history.clear()
            self.semantic_cache.clear()
            self.pending.clear()
            self.semantic_attempts.clear()
            self.first_seen.clear()
            self.evidence_history.reset()
            try:
                post_json(
                    f"{self.tracker_url}/v1/reset",
                    {"session_id": self.session_id},
                    timeout=float(os.environ.get("SPLIT_TRACKER_RESET_TIMEOUT", "30")),
                )
            except SplitServiceError as exc:
                self.last_worker_error = str(exc)

    def worker_status(self) -> dict[str, Any]:
        with self.lock:
            status = self.last_worker_status
            error = self.last_worker_error
            model_id = self.worker_model_id
            quantization = self.worker_quantization
        return {
            "status": status,
            "variant": self.model_variant,
            "model_id": model_id,
            "quantization": quantization,
            "service": "vlm-qwen",
            "error": error,
        }

    def _submit_semantic(self, frame: np.ndarray, track: dict[str, Any], frame_id: int) -> None:
        track_id = int(track["track_id"])
        canonical_id = str(track.get("canonical_track_id") or track.get("metadata", {}).get("canonical_track_id") or f"{self.session_id}:t{track_id}")
        with self.lock:
            cached = self.semantic_cache.get(canonical_id)
            if len(self.pending) >= 2 or time.monotonic() < self.retry_after or canonical_id in self.pending:
                return
            if cached and cached.get("status") == "verified":
                return
            if cached and frame_id - int(cached.get("frame_id", 0)) < 30:
                return
            generation = self.generation
            submitted = time.time()
            revision = self.semantic_attempts.get(canonical_id, 0) + 1
            self.semantic_attempts[canonical_id] = revision
            self.pending.add(canonical_id)
            self.last_worker_status = "processing"
        bbox = [int(round(value)) for value in track["bbox_xyxy"]]
        evidence = self.evidence_history.offer(
            image=frame,
            session_id=self.session_id,
            canonical_track_id=canonical_id,
            raw_track_id=int(track.get("raw_track_id", track.get("metadata", {}).get("raw_track_id", track_id))),
            frame_id=frame_id,
            bbox=bbox,
            confidence=float(track.get("confidence") or 0.0),
        )
        if evidence.evidence_status != "selected":
            with self.lock:
                self.pending.discard(canonical_id)
            return
        payload = {
            "session_id": self.session_id,
            "generation_id": self.generation_id,
            "frame_id": frame_id,
            "track_id": track_id,
            "canonical_track_id": canonical_id,
            "label_revision": revision,
            "evidence_refs": [evidence.evidence_id],
            "evidence_metadata": [evidence.to_dict()],
            "base_class": str(track.get("class_name", "object")),
            "image": encode_frame(self._crop(frame, bbox)),
            "evidence_frames": [evidence.frame_id],
            "semantic_task": self._task,
            "variant": self.model_variant,
        }
        future = self.executor.submit(
            post_json,
            f"{self.semantic_url}/v1/label",
            payload,
            float(os.environ.get("SPLIT_SEMANTIC_TIMEOUT", "180")),
        )
        future.add_done_callback(lambda completed: self._semantic_done(canonical_id, frame_id, completed, generation, submitted))

    def _decision_done(self, result: Any) -> None:
        """Merge a late decision without weakening session/revision fencing."""
        try:
            with self.lock:
                if result.generation_id != self.generation_id or result.session_id != self.session_id:
                    return
                current = self.semantic_cache.get(result.canonical_track_id)
                if current is not None and int(current.get("label_revision", 1)) > result.label_revision:
                    return
                row = dict(current or {})
                row.update({
                    "decision_status": result.status.value,
                    "decision_action": result.action.value,
                    "decision_reason_codes": [code.value for code in result.reason_codes],
                    "decision_policy_version": result.policy_version,
                    "decision_event": result.to_dict(),
                    "semantic_state": result.status.value,
                    "accepted": result.accepted,
                    "label_revision": result.label_revision,
                    "evidence_refs": list(result.evidence_refs),
                    "memory_refs": list(result.memory_refs),
                })
                self.semantic_cache[result.canonical_track_id] = row
                self.last_worker_status = "ready"
        except Exception as exc:  # late decision must never fail the stream
            with self.lock:
                self.last_worker_error = str(exc)

    @staticmethod
    def _crop(frame: np.ndarray, bbox: list[int]) -> np.ndarray:
        height, width = frame.shape[:2]
        padding = 0.05
        box_width = max(1, bbox[2] - bbox[0])
        box_height = max(1, bbox[3] - bbox[1])
        x1 = max(0, min(width - 1, int(bbox[0] - box_width * padding)))
        y1 = max(0, min(height - 1, int(bbox[1] - box_height * padding)))
        x2 = max(x1 + 1, min(width, int(bbox[2] + box_width * padding)))
        y2 = max(y1 + 1, min(height, int(bbox[3] + box_height * padding)))
        crop = frame[y1:y2, x1:x2]
        return crop if crop.size else frame

    def _semantic_done(self, canonical_id: str, frame_id: int, future: Future[Any], generation: int, submitted: float = 0) -> None:
        if generation != self.generation:
            return
        try:
            result = future.result()
            with self.lock:
                if generation != self.generation or result.get("session_id", self.session_id) != self.session_id:
                    return
                result.setdefault("timing", {}).update(submitted=submitted, callback=time.time())
                previous = self.semantic_cache.get(canonical_id)
                if semantic_update_is_newer(result, previous):
                    result.setdefault("evidence_refs", list(result.get("evidence_refs") or []))
                    self.semantic_cache[canonical_id] = result
                    memory_runtime = getattr(self, "memory_runtime", None)
                    if memory_runtime is not None:
                        key = f"{self.session_id}|{canonical_id}|{result.get('label_revision', 1)}"
                        memory_runtime.enqueue_candidate(lambda: None, key)
                    decision_runtime = getattr(self, "decision_runtime", None)
                    if decision_runtime is not None:
                        decision_runtime.submit_semantic(
                            result=result,
                            session_id=self.session_id,
                            generation_id=self.generation_id,
                            canonical_track_id=canonical_id,
                            raw_track_id=result.get("raw_track_id"),
                            evidence_metadata=result.get("evidence_metadata", ()),
                        )
                        self.last_worker_status = "decision_pending"
                self.worker_model_id = result.get("model_id")
                self.worker_quantization = result.get("quantization")
                self.last_worker_status = "ready"
                self.last_worker_error = None
        except Exception as exc:  # noqa: BLE001
            with self.lock:
                if generation != self.generation:
                    return
                self.last_worker_status = "error"
                self.last_worker_error = str(exc)
                self.retry_after = time.monotonic() + 15
        finally:
            with self.lock:
                if generation == self.generation:
                    self.pending.discard(canonical_id)

    def process_frame(self, image: np.ndarray) -> dict[str, Any]:
        if image is None or image.size == 0:
            return {"frame_id": self.frame_index, "detections": [], "all_tracks": [], "worker": self.worker_status()}
        # TrackTrack is stateful; serialize each session's frame sequence.
        with self.frame_lock:
            return self._process_frame_locked(image)

    def _process_frame_locked(self, image: np.ndarray) -> dict[str, Any]:
        with self.lock:
            self.frame_index += 1
            frame_id = self.frame_index
        session = self.session_id
        started = perf_counter()
        encode_started = perf_counter()
        encoded = encode_frame(image)
        encode_ms = (perf_counter() - encode_started) * 1000
        detect_started = perf_counter()
        try:
            detection_payload = post_json(
                f"{self.detector_url}/v1/detect",
                {"schema_version": SCHEMA_VERSION, "session_id": session, "frame_id": frame_id, "image": encoded},
                float(os.environ.get("SPLIT_DETECTOR_TIMEOUT", "30")),
            )
        except Exception as exc:
            raise RuntimeError(f"detector stage failed: {exc}") from exc
        detect_ms = (perf_counter() - detect_started) * 1000
        track_started = perf_counter()
        try:
            tracking_payload = post_json(
                f"{self.tracker_url}/v1/track",
                {"schema_version": SCHEMA_VERSION, "session_id": session, "frame_id": frame_id, "image": encoded, "detections": detection_payload.get("detections", [])},
                float(os.environ.get("SPLIT_TRACKER_TIMEOUT", "10")),
            )
        except Exception as exc:
            raise RuntimeError(f"tracker stage failed: {exc}") from exc
        track_ms = (perf_counter() - track_started) * 1000
        tracks = tracking_payload.get("tracks", [])
        rows: list[dict[str, Any]] = []
        for track in tracks:
            track_id = int(track["track_id"])
            metadata = track.get("metadata") or {}
            canonical_id = str(track.get("canonical_track_id") or metadata.get("canonical_track_id") or f"{self.session_id}:t{track_id}")
            self.first_seen.setdefault(track_id, int(track.get("first_seen_frame", frame_id)))
            semantic = self.semantic_cache.get(canonical_id)
            age = frame_id - self.first_seen[track_id] + 1
            raw_track_id = int(track.get("raw_track_id", metadata.get("raw_track_id", track_id)))
            pending = canonical_id in self.pending
            semantic_state = str(semantic.get("semantic_state", semantic.get("status", "unknown"))) if semantic else "pending" if pending else "candidate" if self.semantic_enabled else "unknown"
            status = "accepted" if semantic_state == "verified" else "unknown" if semantic_state in {"unknown", "rejected", "stale"} else "pending" if semantic_state == "pending" else "waiting" if semantic_state == "candidate" else "base"
            label, title, badge = display_fields(track_id, str(track.get("class_name", "object")), semantic, status)
            bbox = [int(round(value)) for value in track["bbox_xyxy"]]
            confidence = float(semantic.get("confidence", track.get("confidence") or 0.0)) if semantic and semantic.get("accepted") else float(track.get("confidence") or 0.0)
            thumb, score, chosen = representative_crop(image, bbox, frame_id, self.track_history.get(track_id))
            item: dict[str, Any] = {
                "track_id": track_id,
                "raw_track_id": raw_track_id,
                "canonical_track_id": canonical_id,
                "persistent_object_id": track.get("persistent_object_id", metadata.get("persistent_object_id")),
                "identity_status": track.get("identity_status", metadata.get("identity_status", "continued")),
                "identity_confidence": track.get("identity_confidence", metadata.get("identity_confidence", 1.0)),
                "identity_gap_frames": int(track.get("identity_gap_frames", metadata.get("identity_gap_frames", 0))),
                "session_id": self.session_id,
                "generation_id": self.generation_id,
                "semantic_state": semantic_state,
                "bbox": bbox,
                "confidence": round(confidence, 4),
                "class_id": int(track.get("class_id", 0)),
                "class_name": label,
                "base_class": str(track.get("class_name", "object")),
                "ten_doi_tuong": title,
                "nhan": badge,
                "semantic_status": status,
                "image_data": thumb, "thumbnail_score": score, "thumbnail_frame": chosen,
            }
            if semantic:
                item["semantic_timing"] = semantic.get("timing")
                item["parse_error"] = semantic.get("parse_error")
                item["fine_label"] = semantic.get("fine_label")
                item["attributes"] = semantic.get("attributes") or {}
                item["semantic_provenance"] = semantic.get("provenance")
                item["evidence_refs"] = semantic.get("evidence_refs") or (semantic.get("provenance") or {}).get("evidence_refs", [])
                item["label_revision"] = int(semantic.get("label_revision", 1))
                item["uncertainty"] = float(semantic.get("uncertainty", 1.0))
                for key in ("decision_status", "decision_action", "decision_reason_codes", "decision_policy_version", "decision_event", "memory_refs"):
                    if key in semantic:
                        item[key] = semantic[key]
            previous = self.track_history.get(track_id)
            if previous and previous.get("image_data") and not item["image_data"]:
                item["image_data"] = previous["image_data"]
            item["first_seen_frame"] = self.first_seen[track_id]
            item["last_seen_frame"] = frame_id
            self.track_history[track_id] = item
            rows.append(item)
            should_retry = semantic is not None and not semantic.get("accepted") and frame_id - int(semantic.get("frame_id", 0)) >= 30
            if self.semantic_enabled and age >= int(os.environ.get("SPLIT_MIN_TRACK_AGE", "4")) and (not semantic or should_retry) and not pending:
                self._submit_semantic(image, track, frame_id)
        # Apply late Qwen results to historical rows as well as currently visible rows.
        for track_id, history_row in self.track_history.items():
            canonical_id = str(history_row.get("canonical_track_id") or f"{self.session_id}:t{track_id}")
            semantic = self.semantic_cache.get(canonical_id)
            if not semantic:
                continue
            history_row["semantic_timing"] = semantic.get("timing")
            history_row["parse_error"] = semantic.get("parse_error")
            history_row["semantic_state"] = semantic.get("semantic_state", semantic.get("status", "unknown"))
            for key in ("decision_status", "decision_action", "decision_reason_codes", "decision_policy_version", "decision_event", "memory_refs"):
                if key in semantic:
                    history_row[key] = semantic[key]
            if not semantic.get("accepted"):
                history_row["semantic_status"] = "unknown"
                continue
            label, title, badge = display_fields(
                track_id,
                str(history_row.get("base_class", "object")),
                semantic,
                "accepted",
            )
            history_row.update(
                class_name=label,
                ten_doi_tuong=title,
                nhan=badge,
                semantic_status="accepted",
                confidence=round(float(semantic.get("confidence", history_row.get("confidence", 0.0))), 4),
                fine_label=semantic.get("fine_label"),
                attributes=semantic.get("attributes") or {},
            )
        # Keep the history in first-seen order.  Sorting by semantic status or
        # last-seen frame made the UI reorder the entire list on every update.
        all_tracks = sorted(
            self.track_history.values(),
            key=lambda row: (row.get("first_seen_frame", 0), row.get("track_id", 0)),
        )
        return adapt_frame_result({
            "schema_version": SCHEMA_VERSION,
            "session_id": self.session_id,
            "generation_id": self.generation_id,
            "frame_id": frame_id,
            "detections": rows,
            "all_tracks": all_tracks,
            "worker": self.worker_status(),
            "timing": {
                "encode_ms": round(encode_ms, 2),
                "detect_ms": round(detect_ms, 2),
                "track_ms": round(track_ms, 2),
                "total_ms": round((perf_counter() - started) * 1000, 2),
                "qwen_pending": len(self.pending),
                "decision_pending": getattr(self, "decision_runtime", None).diagnostics().get("pending", 0) if getattr(self, "decision_runtime", None) is not None else 0,
            },
            "identity_diagnostics": tracking_payload.get("identity_diagnostics", {}),
        }, semantic_enabled=self.semantic_enabled)

    def close(self) -> None:
        decision_runtime = getattr(self, "decision_runtime", None)
        if decision_runtime is not None:
            decision_runtime.close()
        memory_runtime = getattr(self, "memory_runtime", None)
        if memory_runtime is not None:
            memory_runtime.close()
        self.executor.shutdown(wait=False, cancel_futures=True)
