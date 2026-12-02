"""Versioned JSON contracts shared by the split inference services."""

from __future__ import annotations

import base64
from typing import Any

import cv2
import numpy as np

SCHEMA_VERSION = "vlm.split.v1"

# Event contracts are additive to the existing split-service wire version.
try:
    from football_tracking.contracts import (  # type: ignore[import-not-found]
        CONTRACT_SCHEMA_VERSION,
        DECISION_SCHEMA_VERSION,
        DETECTION_SCHEMA_VERSION,
        SEMANTIC_EVIDENCE_SCHEMA_VERSION,
        SEMANTIC_LABEL_SCHEMA_VERSION,
        TRACK_SCHEMA_VERSION,
        ContractError,
        DecisionEvent,
        DetectionEvent,
        EventStatus,
        IdentityStatus,
        SemanticEvidence,
        SemanticLabel,
        TrackEvent,
        semantic_update_is_newer,
    )
except ImportError:  # Keep legacy AST-extracted tests importable.
    CONTRACT_SCHEMA_VERSION = "vlm.contracts.v1"
    DETECTION_SCHEMA_VERSION = "detection.v1"
    TRACK_SCHEMA_VERSION = "track.v1"
    SEMANTIC_EVIDENCE_SCHEMA_VERSION = "semantic_evidence.v1"
    SEMANTIC_LABEL_SCHEMA_VERSION = "semantic_label.v1"
    DECISION_SCHEMA_VERSION = "decision.v1"
    ContractError = ValueError
    DecisionEvent = DetectionEvent = SemanticEvidence = SemanticLabel = TrackEvent = object
    EventStatus = IdentityStatus = object

    def semantic_update_is_newer(candidate, current):
        if current is None:
            return True
        return int(candidate.get("label_revision", 0)) > int(current.get("label_revision", 0))


def encode_frame(image: np.ndarray, quality: int = 85) -> str:
    ok, encoded = cv2.imencode(
        ".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)]
    )
    if not ok:
        raise ValueError("Could not encode frame as JPEG")
    return base64.b64encode(encoded.tobytes()).decode("ascii")


def decode_frame(value: str) -> np.ndarray:
    try:
        raw = base64.b64decode(value, validate=True)
        array = np.frombuffer(raw, dtype=np.uint8)
        image = cv2.imdecode(array, cv2.IMREAD_COLOR)
    except Exception as exc:  # noqa: BLE001
        raise ValueError("Invalid base64 JPEG frame") from exc
    if image is None or image.size == 0:
        raise ValueError("Frame does not contain a decodable image")
    return image


def detection_contract(item: dict[str, Any]) -> dict[str, Any]:
    bbox = item.get("bbox_xyxy", item.get("bbox"))
    if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
        raise ValueError("Detection bbox must contain four coordinates")
    return {
        "detection_id": str(item.get("detection_id", "")),
        "bbox_xyxy": [float(value) for value in bbox],
        "confidence": float(item.get("confidence", 0.0)),
        "class_id": int(item.get("class_id", 0)),
        "class_name": str(item.get("class_name", "object")),
    }


def track_contract(item: dict[str, Any]) -> dict[str, Any]:
    bbox = item.get("bbox_xyxy", item.get("bbox"))
    if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
        raise ValueError("Track bbox must contain four coordinates")
    return {
        "track_id": int(item["track_id"]),
        "bbox_xyxy": [float(value) for value in bbox],
        "confidence": item.get("confidence"),
        "class_id": int(item.get("class_id", 0)),
        "class_name": str(item.get("class_name", "object")),
        "confirmed": bool(item.get("confirmed", True)),
        "time_since_update": int(item.get("time_since_update", 0)),
        "hits": item.get("hits"),
        "first_seen_frame": int(item.get("first_seen_frame", 0)),
        "last_seen_frame": int(item.get("last_seen_frame", item.get("frame_index", 0))),
        "metadata": dict(item.get("metadata") or {}),
    }
