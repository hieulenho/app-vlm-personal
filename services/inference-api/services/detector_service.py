"""Private YOLO detector service for the split realtime pipeline."""

from __future__ import annotations

import os
import threading
from typing import Any

import numpy as np
from fastapi import FastAPI, HTTPException

from .contracts import SCHEMA_VERSION, decode_frame
from .runtime import build_tracking_config, resolve_checkpoint
from .internal_auth import InternalAuthMiddleware

app = FastAPI(title="VLM YOLO detector", version="1.0")
app.add_middleware(InternalAuthMiddleware)
_detector: Any | None = None
_config: Any | None = None
_checkpoint_type = "yolo"
_preprocessor: Any | None = None
_prediction: Any | None = None
_to_detections: Any | None = None
_standard_detectors: dict[tuple[str, bool, bool], Any] = {}
_load_lock = threading.Lock()


def _standard_detector(model_name: str, use_gpu: bool, use_tensorrt: bool) -> Any:
    key = (model_name, use_gpu, use_tensorrt)
    detector = _standard_detectors.get(key)
    if detector is not None:
        return detector
    from app.core.config import settings
    from app.models.object_detector import MilitaryObjectDetector

    detector = MilitaryObjectDetector(
        model_path=f"{model_name}.pt",
        confidence=settings.YOLO_CONFIDENCE,
        target_classes=settings.TARGET_CLASSES,
        prefer_gpu=use_gpu,
        use_tensorrt=use_tensorrt,
    )
    _standard_detectors[key] = detector
    return detector


def _load() -> None:
    global _detector, _config, _checkpoint_type, _preprocessor, _prediction, _to_detections
    if _detector is not None:
        return
    with _load_lock:
        if _detector is not None:
            return
        _load_locked()


def _load_locked() -> None:
    global _detector, _config, _checkpoint_type, _preprocessor, _prediction, _to_detections
    from football_tracking.detection.detector_factory import create_detector
    from football_tracking.detection.preprocessing import FramePreprocessor
    from football_tracking.tracking.pipeline import (
        all_detections_from_prediction,
        predict_tracking_frame,
    )

    _, _config, root = build_tracking_config()
    checkpoint, _checkpoint_type = resolve_checkpoint(_config, root)
    _preprocessor = FramePreprocessor(
        mode=_config.preprocessing_mode,
        clahe_clip_limit=_config.clahe_clip_limit,
        clahe_grid_size=_config.clahe_grid_size,
        low_light_threshold=_config.low_light_threshold,
    )
    _detector = create_detector(
        _config.model,
        checkpoint,
        device=_config.device,
        half=_config.half,
    )
    _detector.load_model()
    _prediction = predict_tracking_frame
    _to_detections = all_detections_from_prediction


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "healthy", "service": "yolo", "schema_version": SCHEMA_VERSION}


@app.get("/ready")
def ready() -> dict[str, Any]:
    try:
        _load()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"status": "ready", "service": "yolo", "schema_version": SCHEMA_VERSION}


@app.post("/v1/detect")
def detect(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        image = decode_frame(str(payload["image"]))
        model_name = str(payload.get("model", "vlm_yolo26")).strip().lower()
        if model_name.startswith("yolov8") and model_name[6:] in {"n", "s", "m", "l", "x"}:
            detector = _standard_detector(
                model_name,
                bool(payload.get("use_gpu", True)),
                bool(payload.get("use_tensorrt", False)),
            )
            rows = []
            for index, item in enumerate(detector.detect_objects(image)):
                rows.append({
                    "detection_id": f"{payload.get('frame_id', 0)}:{index}",
                    "bbox_xyxy": [float(value) for value in item["bbox"]],
                    "confidence": float(item["confidence"]),
                    "class_id": int(item["class_id"]),
                    "class_name": str(item["class_name"]),
                })
            return {
                "schema_version": SCHEMA_VERSION,
                "session_id": str(payload.get("session_id", "default")),
                "frame_id": int(payload.get("frame_id", 0)),
                "image_width": int(image.shape[1]),
                "image_height": int(image.shape[0]),
                "detections": rows,
            }

        _load()
        frame_id = int(payload["frame_id"])
        height, width = image.shape[:2]
        prepared = _preprocessor.process(image)
        raw = _prediction(_detector, prepared.frame, _config, preprocessed=True)
        detections = _to_detections(
            raw,
            frame_id,
            str(payload.get("session_id", "default")),
            width,
            height,
            _config,
            _checkpoint_type,
        )
        rows = []
        for index, detection in enumerate(detections):
            row = detection.to_dict()
            row["detection_id"] = f"{frame_id}:{index}"
            row["bbox_xyxy"] = [float(value) for value in row.pop("bbox_xyxy")]
            row.pop("bbox_ltwh", None)
            rows.append(row)
        return {
            "schema_version": SCHEMA_VERSION,
            "session_id": str(payload.get("session_id", "default")),
            "frame_id": frame_id,
            "image_width": width,
            "image_height": height,
            "detections": rows,
        }
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc
