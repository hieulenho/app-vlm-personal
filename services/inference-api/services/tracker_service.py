"""Private stateful TrackTrack service for the split realtime pipeline."""

from __future__ import annotations

import os
import threading
import time
from dataclasses import replace
from typing import Any, Any as TypingAny

from fastapi import FastAPI, HTTPException

from .contracts import SCHEMA_VERSION, decode_frame
from .runtime import build_tracking_config, tracking_root
from .internal_auth import InternalAuthMiddleware

app = FastAPI(title="VLM tracker", version="1.0")
app.add_middleware(InternalAuthMiddleware)
_sessions: dict[str, TypingAny] = {}
_session_last_access: dict[str, float] = {}
_lock = threading.RLock()
_MAX_SESSIONS = int(os.environ.get("VLM_TRACKER_MAX_SESSIONS", "32"))
_SESSION_TTL = float(os.environ.get("VLM_TRACKER_SESSION_TTL_SECONDS", "1800"))


class TrackerSession:
    def __init__(self, session_id: str = "default") -> None:
        self.session_id = str(session_id)
        task, self.config, _ = build_tracking_config()
        from football_tracking.tracking.class_stabilizer import TrackClassStabilizer
        from football_tracking.tracking.identity_resolver import IdentityResolver
        from football_tracking.tracking.tracker_factory import create_tracker

        self.tracker = create_tracker(
            self.config.tracker_name,
            self.config.tracker_config,
            device=self.config.device,
        )
        self.stabilizer = (
            TrackClassStabilizer(
                history_frames=self.config.class_history_frames,
                switch_margin=self.config.class_switch_margin,
            )
            if self.config.stabilize_classes
            else None
        )
        identity = getattr(task, "identity", {}) or {}
        read_identity = (
            lambda name, default: identity.get(name, default)
            if isinstance(identity, dict)
            else getattr(identity, name, default)
        )
        self.identity_resolver = IdentityResolver(
            session_id=self.session_id,
            reattach_window_frames=int(read_identity("reattach_window_frames", 60)),
            max_center_distance=float(read_identity("max_center_distance", 0.20)),
            min_match_score=float(read_identity("min_match_score", 0.78)),
            ambiguity_margin=float(read_identity("ambiguity_margin", 0.10)),
            max_size_ratio=float(read_identity("max_size_ratio", 2.0)),
        )
        self.last_frame = 0
        self.shot_index = 0
        self.first_seen: dict[int, int] = {}
        self.last_seen: dict[int, int] = {}
        self.lock = threading.RLock()
        self.tracker.reset()

    def reset(self) -> None:
        with self.lock:
            self.tracker.reset()
            if self.stabilizer is not None:
                self.stabilizer.reset()
            self.identity_resolver.reset()
            self.last_frame = 0
            self.shot_index = 0
            self.first_seen.clear()
            self.last_seen.clear()

    def update(self, payload: dict[str, TypingAny]) -> dict[str, TypingAny]:
        import cv2
        from football_tracking.data.schemas import BoundingBoxXYXY
        from football_tracking.tracking.schemas import TrackerDetection

        frame_id = int(payload["frame_id"])
        if frame_id <= self.last_frame:
            raise ValueError(f"stale frame_id {frame_id}; last frame is {self.last_frame}")
        image = decode_frame(str(payload["image"]))
        height, width = image.shape[:2]
        detections = []
        for row in payload.get("detections", []):
            bbox = row["bbox_xyxy"]
            detections.append(
                TrackerDetection.from_xyxy(
                    frame_index=frame_id,
                    sequence_name="realtime",
                    bbox_xyxy=BoundingBoxXYXY(*[float(value) for value in bbox]),
                    confidence=float(row.get("confidence", 0.0)),
                    class_id=int(row.get("class_id", 0)),
                    class_name=str(row.get("class_name", "object")),
                    metadata={"detection_id": row.get("detection_id")},
                )
            )
        tracked_ids = self.config.tracker_class_ids
        if tracked_ids is not None:
            tracked = [item for item in detections if item.class_id in set(tracked_ids)]
        else:
            tracked = detections
        with self.lock:
            tracks = self.tracker.update(
                frame_id,
                "realtime",
                tracked,
                image,
                width,
                height,
            )
            tracks = [
                replace(track, metadata={**track.metadata, "shot_index": self.shot_index})
                for track in tracks
            ]
            if self.stabilizer is not None:
                tracks = self.stabilizer.update(tracks, frame_id)
            tracks = self.identity_resolver.update(
                tracks,
                frame_id,
                image_width=width,
                image_height=height,
            )
            self.last_frame = frame_id
            for track in tracks:
                track_id = int(track.track_id)
                self.first_seen.setdefault(track_id, frame_id)
                self.last_seen[track_id] = frame_id
        rows = []
        for track in tracks:
            row = track.to_dict()
            row["bbox_xyxy"] = [float(value) for value in row.pop("bbox_xyxy")]
            row.pop("bbox_ltwh", None)
            row["first_seen_frame"] = self.first_seen[int(track.track_id)]
            row["last_seen_frame"] = self.last_seen[int(track.track_id)]
            metadata = row.get("metadata") or {}
            row["raw_track_id"] = int(metadata.get("raw_track_id", track.track_id))
            row["canonical_track_id"] = str(metadata.get("canonical_track_id", f"{self.session_id}:t{track.track_id}"))
            row["persistent_object_id"] = metadata.get("persistent_object_id")
            row["identity_status"] = metadata.get("identity_status", "continued")
            row["identity_confidence"] = float(metadata.get("identity_confidence", 1.0))
            row["identity_gap_frames"] = int(metadata.get("identity_gap_frames", 0))
            row["session_id"] = self.session_id
            row["generation_id"] = self.identity_resolver.generation_id
            rows.append(row)
        return {
            "schema_version": SCHEMA_VERSION,
            "session_id": str(payload.get("session_id", "default")),
            "frame_id": frame_id,
            "image_width": width,
            "image_height": height,
            "tracks": rows,
            "active_track_ids": [int(row["track_id"]) for row in rows],
            "identity_diagnostics": self.identity_resolver.diagnostics(),
            "generation_id": self.identity_resolver.generation_id,
        }


def _session(session_id: str) -> TrackerSession:
    now = time.monotonic()
    with _lock:
        for stale_id, last_access in list(_session_last_access.items()):
            if now - last_access > _SESSION_TTL:
                _sessions.pop(stale_id, None)
                _session_last_access.pop(stale_id, None)
        if session_id not in _sessions:
            if len(_sessions) >= _MAX_SESSIONS:
                oldest = min(_session_last_access, key=_session_last_access.get)
                _sessions.pop(oldest, None)
                _session_last_access.pop(oldest, None)
            _sessions[session_id] = TrackerSession(session_id=session_id)
        _session_last_access[session_id] = now
        return _sessions[session_id]


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "healthy", "service": "tracking", "schema_version": SCHEMA_VERSION}


@app.get("/ready")
def ready() -> dict[str, Any]:
    try:
        _, config, root = build_tracking_config()
        checkpoint = root / str(config.tracker_config)
        if not checkpoint.is_file():
            raise RuntimeError("tracker configuration is unavailable")
        return {"status": "ready", "service": "tracking", "schema_version": SCHEMA_VERSION,
                "sessions": len(_sessions), "reid": bool(getattr(config, "tracker_name", ""))}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="tracker runtime unavailable") from exc


@app.post("/v1/reset")
def reset(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    body = payload or {}
    session_id = str(body.get("session_id", "default"))
    if body.get("delete"):
        with _lock:
            _sessions.pop(session_id, None)
            _session_last_access.pop(session_id, None)
    else:
        _session(session_id).reset()
    return {"success": True, "session_id": session_id, "schema_version": SCHEMA_VERSION}


@app.post("/v1/track")
def track(payload: dict[str, Any]) -> dict[str, Any]:
    session_id = str(payload.get("session_id", "default"))
    try:
        return _session(session_id).update(payload)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc
