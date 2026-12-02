"""Bounded, deterministic evidence selection for semantic inference."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
import hashlib
import math
from typing import Any

import cv2
import numpy as np

SCHEMA_VERSION = "evidence.v1"
STATUSES = frozenset({"candidate", "selected", "rejected", "expired", "invalid"})


@dataclass(frozen=True)
class EvidencePolicy:
    max_evidence_per_track: int = 2
    min_crop_width: int = 24
    min_crop_height: int = 24
    min_quality_score: float = 0.25
    min_frame_interval: int = 12
    duplicate_threshold: float = 0.08
    replacement_margin: float = 0.08
    max_history_per_track: int = 16
    evidence_ttl: int = 180
    max_pending_evidence: int = 2
    crop_padding: float = 0.05

    def __post_init__(self) -> None:
        if self.max_evidence_per_track < 1 or self.max_history_per_track < 1 or self.max_pending_evidence < 1:
            raise ValueError("evidence limits must be positive")
        if self.min_crop_width < 1 or self.min_crop_height < 1 or self.min_frame_interval < 0 or self.evidence_ttl < 1:
            raise ValueError("evidence dimensions and intervals are invalid")
        if not 0 <= self.min_quality_score <= 1 or not 0 <= self.duplicate_threshold <= 1 or not 0 <= self.replacement_margin <= 1:
            raise ValueError("evidence thresholds must be in [0, 1]")

    @classmethod
    def from_task(cls, task: dict[str, Any] | None = None, overrides: dict[str, Any] | None = None, environ: dict[str, str] | None = None) -> "EvidencePolicy":
        task = dict(task or {})
        overrides = dict(overrides or {})
        environ = dict(environ or {})
        aliases = {
            "max_evidence_per_track": "max_evidence_images",
            "min_quality_score": "minimum_crop_quality",
            "min_frame_interval": "evidence_interval_frames",
            "replacement_margin": "replacement_quality_margin",
        }
        values: dict[str, Any] = {}
        base = cls()
        for name in base.__dataclass_fields__:
            value = getattr(base, name)
            if name in task:
                value = task[name]
            if aliases.get(name) in task:
                value = task[aliases[name]]
            env_key = "EVIDENCE_" + name.upper()
            if env_key in environ:
                value = environ[env_key]
            if name in overrides:
                value = overrides[name]
            if name in {"max_evidence_per_track", "min_crop_width", "min_crop_height", "min_frame_interval", "max_history_per_track", "evidence_ttl", "max_pending_evidence"}:
                value = int(value)
            else:
                value = float(value)
            values[name] = value
        return cls(**values)

    def to_dict(self) -> dict[str, Any]:
        return {**self.__dict__, "schema_version": SCHEMA_VERSION}


@dataclass(frozen=True)
class EvidenceRecord:
    evidence_id: str
    session_id: str
    canonical_track_id: str
    frame_id: int
    bbox_xyxy: tuple[float, float, float, float]
    crop_bbox_xyxy: tuple[int, int, int, int]
    image_hash: str
    sharpness_score: float
    size_score: float
    visibility_score: float
    occlusion_score: float
    quality_score: float
    temporal_distance: int
    duplicate_group: str
    selection_reason: str
    source_frame_age: int
    evidence_status: str
    timestamp: str
    raw_track_id: int | None = None
    persistent_object_id: str | None = None
    schema_version: str = SCHEMA_VERSION

    def __post_init__(self) -> None:
        if self.schema_version != SCHEMA_VERSION or self.evidence_status not in STATUSES:
            raise ValueError("invalid evidence schema or status")
        if not self.session_id or not self.canonical_track_id or not self.image_hash:
            raise ValueError("evidence identity and image_hash are required")
        if self.frame_id < 1 or not 0 <= self.quality_score <= 1:
            raise ValueError("invalid evidence frame or quality")

    def to_dict(self) -> dict[str, Any]:
        result = dict(self.__dict__)
        result["bbox_xyxy"] = list(self.bbox_xyxy)
        result["crop_bbox_xyxy"] = list(self.crop_bbox_xyxy)
        return result


def _valid_bbox(bbox: Any) -> bool:
    if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
        return False
    try:
        values = [float(value) for value in bbox]
    except (TypeError, ValueError):
        return False
    return all(math.isfinite(value) for value in values) and values[0] < values[2] and values[1] < values[3]


def _clip_bbox(bbox: list[float], width: int, height: int, padding: float) -> tuple[int, int, int, int] | None:
    if not _valid_bbox(bbox) or width < 1 or height < 1:
        return None
    x1, y1, x2, y2 = bbox
    pad_x, pad_y = (x2 - x1) * padding, (y2 - y1) * padding
    clipped = (max(0, int(x1 - pad_x)), max(0, int(y1 - pad_y)), min(width, int(x2 + pad_x)), min(height, int(y2 + pad_y)))
    return clipped if clipped[2] > clipped[0] and clipped[3] > clipped[1] else None


def _hash_crop(crop: np.ndarray) -> str:
    small = cv2.resize(crop, (32, 32), interpolation=cv2.INTER_AREA)
    return hashlib.sha256(small.tobytes()).hexdigest()


def _distance(left: np.ndarray, right: np.ndarray) -> float:
    left = cv2.resize(left, (32, 32)).astype(np.float32) / 255.0
    right = cv2.resize(right, (32, 32)).astype(np.float32) / 255.0
    return float(np.mean(np.abs(left - right)))


def score_crop(crop: np.ndarray, *, source_area: float, visible_fraction: float, confidence: float = 1.0, occlusion: float = 0.0) -> dict[str, float]:
    if crop is None or not isinstance(crop, np.ndarray) or crop.size == 0:
        return {"sharpness_score": 0.0, "size_score": 0.0, "visibility_score": 0.0, "occlusion_score": 0.0, "quality_score": 0.0}
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
    sharpness = min(1.0, float(cv2.Laplacian(gray, cv2.CV_64F).var()) / 250.0)
    size = min(1.0, math.sqrt(max(0.0, source_area)) / 128.0)
    visibility = max(0.0, min(1.0, float(visible_fraction)))
    occlusion_score = max(0.0, min(1.0, 1.0 - float(occlusion)))
    quality = 0.30 * sharpness + 0.20 * size + 0.20 * visibility + 0.15 * occlusion_score + 0.15 * max(0.0, min(1.0, confidence))
    return {"sharpness_score": sharpness, "size_score": size, "visibility_score": visibility, "occlusion_score": occlusion_score, "quality_score": quality}


@dataclass
class EvidenceHistory:
    policy: EvidencePolicy = field(default_factory=EvidencePolicy)
    _records: dict[str, list[EvidenceRecord]] = field(default_factory=dict)
    _crops: dict[str, list[tuple[int, np.ndarray]]] = field(default_factory=dict)

    def reset(self, session_id: str | None = None) -> None:
        if session_id is None:
            self._records.clear(); self._crops.clear(); return
        for key in list(self._records):
            if key.startswith(session_id + "|"):
                self._records.pop(key, None); self._crops.pop(key, None)

    def expire(self, frame_id: int) -> None:
        for key, records in list(self._records.items()):
            kept = [record for record in records if frame_id - record.frame_id <= self.policy.evidence_ttl]
            self._records[key] = kept
            self._crops[key] = [(frame, crop) for frame, crop in self._crops.get(key, []) if frame_id - frame <= self.policy.evidence_ttl]

    def records(self, session_id: str, canonical_track_id: str) -> list[EvidenceRecord]:
        return list(self._records.get(f"{session_id}|{canonical_track_id}", []))

    def offer(self, *, image: np.ndarray, session_id: str, canonical_track_id: str, raw_track_id: int | None, frame_id: int, bbox: list[float], confidence: float = 1.0, occlusion: float = 0.0) -> EvidenceRecord:
        key = f"{session_id}|{canonical_track_id}"
        if image is None or not isinstance(image, np.ndarray) or image.size == 0 or not _valid_bbox(bbox):
            invalid_hash = hashlib.sha256(f"invalid|{session_id}|{canonical_track_id}|{frame_id}".encode()).hexdigest()
            return EvidenceRecord(f"invalid-{frame_id}", session_id, canonical_track_id, frame_id, tuple(float(x) for x in bbox) if _valid_bbox(bbox) else (0, 0, 0, 0), (0, 0, 0, 0), invalid_hash, 0, 0, 0, 0, 0, 0, "invalid", "invalid_crop", 0, "invalid", datetime.now(UTC).isoformat(), raw_track_id)
        height, width = image.shape[:2]
        crop_box = _clip_bbox(bbox, width, height, self.policy.crop_padding)
        if crop_box is None or crop_box[2] - crop_box[0] < self.policy.min_crop_width or crop_box[3] - crop_box[1] < self.policy.min_crop_height:
            invalid_hash = hashlib.sha256(f"invalid|{session_id}|{canonical_track_id}|{frame_id}|small".encode()).hexdigest()
            return EvidenceRecord(f"invalid-{session_id}-{frame_id}", session_id, canonical_track_id, frame_id, tuple(float(x) for x in bbox), crop_box or (0, 0, 0, 0), invalid_hash, 0, 0, 0, 0, 0, 0, "invalid", "crop_too_small", 0, "invalid", datetime.now(UTC).isoformat(), raw_track_id)
        crop = image[crop_box[1]:crop_box[3], crop_box[0]:crop_box[2]]
        metrics = score_crop(crop, source_area=(bbox[2] - bbox[0]) * (bbox[3] - bbox[1]), visible_fraction=1.0 - max(0, -min(bbox[0], bbox[1])) / max(1.0, width + height), confidence=confidence, occlusion=occlusion)
        image_hash = _hash_crop(crop)
        records = self._records.setdefault(key, [])
        crops = self._crops.setdefault(key, [])
        for record, (_, previous_crop) in zip(records, crops):
            if record.image_hash == image_hash or _distance(crop, previous_crop) <= self.policy.duplicate_threshold:
                return EvidenceRecord(f"duplicate-{session_id}-{frame_id}", session_id, canonical_track_id, frame_id, tuple(float(x) for x in bbox), crop_box, image_hash, **metrics, temporal_distance=frame_id - record.frame_id, duplicate_group=record.duplicate_group, selection_reason="duplicate_suppressed", source_frame_age=0, evidence_status="rejected", timestamp=datetime.now(UTC).isoformat(), raw_track_id=raw_track_id)
        nearest = min((abs(frame_id - record.frame_id) for record in records), default=self.policy.min_frame_interval)
        status = "candidate" if metrics["quality_score"] >= self.policy.min_quality_score and nearest >= self.policy.min_frame_interval else "rejected"
        reason = "quality_and_temporal_gate" if status == "candidate" else "frame_interval_or_quality"
        record = EvidenceRecord(hashlib.sha256(f"{session_id}|{canonical_track_id}|{frame_id}|{image_hash}".encode()).hexdigest()[:24], session_id, canonical_track_id, frame_id, tuple(float(x) for x in bbox), crop_box, image_hash, **metrics, temporal_distance=nearest, duplicate_group=image_hash[:12], selection_reason=reason, source_frame_age=0, evidence_status=status, timestamp=datetime.now(UTC).isoformat(), raw_track_id=raw_track_id)
        if status == "candidate":
            if not records:
                status = "selected"
                reason = "first_quality_evidence"
                record = EvidenceRecord(**{**record.__dict__, "evidence_status": status, "selection_reason": reason})
            selected = sorted([*records, record], key=lambda item: (-item.quality_score, item.frame_id))
            chosen = selected[:self.policy.max_evidence_per_track]
            if record not in chosen and record.quality_score <= max((item.quality_score for item in records), default=0) + self.policy.replacement_margin:
                record = EvidenceRecord(**{**record.__dict__, "evidence_status": "rejected", "selection_reason": "replacement_margin"})
            else:
                records[:] = [item for item in records if item.evidence_status != "selected"]
                records[:] = [item if item.evidence_id != record.evidence_id else EvidenceRecord(**{**item.__dict__, "evidence_status": "selected"}) for item in records + [record]]
                crops.append((frame_id, crop)); crops[:] = crops[-self.policy.max_history_per_track:]
        records[:] = records[-self.policy.max_history_per_track:]
        return record
