"""Conservative session-local continuity for short raw tracker ID gaps."""

from __future__ import annotations

from dataclasses import dataclass, replace
from math import hypot
from typing import Any

from football_tracking.tracking.schemas import TrackOutput


@dataclass
class _IdentityState:
    canonical_id: int
    raw_id: int
    frame_index: int
    bbox: tuple[float, float, float, float]
    class_id: int
    class_name: str


class IdentityResolver:
    """Map transient tracker IDs to stable IDs without forced ambiguous merges."""

    def __init__(
        self,
        *,
        session_id: str = "default",
        reattach_window_frames: int = 60,
        max_center_distance: float = 0.20,
        min_match_score: float = 0.78,
        ambiguity_margin: float = 0.10,
        max_size_ratio: float = 2.0,
    ) -> None:
        if not str(session_id).strip():
            raise ValueError("session_id must not be empty")
        self.session_id = str(session_id)
        self.generation_id = 0
        self._persistent_bindings: dict[int, str] = {}
        if reattach_window_frames < 1:
            raise ValueError("reattach_window_frames must be >= 1")
        if not 0.0 < max_center_distance <= 1.0:
            raise ValueError("max_center_distance must be in (0, 1]")
        if not 0.0 <= min_match_score <= 1.0:
            raise ValueError("min_match_score must be in [0, 1]")
        if ambiguity_margin < 0.0:
            raise ValueError("ambiguity_margin must be >= 0")
        if max_size_ratio < 1.0:
            raise ValueError("max_size_ratio must be >= 1")
        self.reattach_window_frames = int(reattach_window_frames)
        self.max_center_distance = float(max_center_distance)
        self.min_match_score = float(min_match_score)
        self.ambiguity_margin = float(ambiguity_margin)
        self.max_size_ratio = float(max_size_ratio)
        self._raw_to_canonical: dict[int, int] = {}
        self._active: dict[int, _IdentityState] = {}
        self._lost: dict[int, _IdentityState] = {}
        self._next_id = 1
        self._next_canonical_seq = 1
        self._canonical_seq_by_id: dict[int, int] = {}
        self._diagnostics = {"continued": 0, "new": 0, "reattached": 0, "ambiguous": 0, "rejected": 0}

    def reset(self) -> None:
        self.generation_id += 1
        self._persistent_bindings.clear()
        self._raw_to_canonical.clear()
        self._active.clear()
        self._lost.clear()
        self._next_id = 1
        self._next_canonical_seq = 1
        self._canonical_seq_by_id.clear()
        for key in self._diagnostics:
            self._diagnostics[key] = 0

    def bind_persistent_object_id(self, canonical_id: int, persistent_object_id: str) -> None:
        persistent_object_id = str(persistent_object_id).strip()
        if not persistent_object_id:
            raise ValueError("persistent_object_id must not be empty")
        self._persistent_bindings[int(canonical_id)] = persistent_object_id

    def diagnostics(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "generation_id": self.generation_id,
            **self._diagnostics,
            "active": len(self._active),
            "lost": len(self._lost),
            "aliases": len(self._raw_to_canonical),
        }

    @staticmethod
    def _box(track: TrackOutput) -> tuple[float, float, float, float]:
        box = track.bbox_xyxy
        return float(box.x1), float(box.y1), float(box.x2), float(box.y2)

    @staticmethod
    def _center(box: tuple[float, float, float, float]) -> tuple[float, float]:
        return ((box[0] + box[2]) / 2.0, (box[1] + box[3]) / 2.0)

    @staticmethod
    def _area(box: tuple[float, float, float, float]) -> float:
        return max(1.0, box[2] - box[0]) * max(1.0, box[3] - box[1])

    @classmethod
    def _iou(cls, left: tuple[float, float, float, float], right: tuple[float, float, float, float]) -> float:
        x1, y1 = max(left[0], right[0]), max(left[1], right[1])
        x2, y2 = min(left[2], right[2]), min(left[3], right[3])
        intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)
        return intersection / max(1.0, cls._area(left) + cls._area(right) - intersection)

    @staticmethod
    def _compatible(left: _IdentityState, track: TrackOutput) -> bool:
        # Vehicle detector classes can flicker between car/bus/truck; keep those
        # in one association family while preventing person/vehicle merges.
        vehicle = {2, 5, 7}
        left_vehicle = left.class_id in vehicle
        right_vehicle = int(track.class_id) in vehicle
        return left_vehicle == right_vehicle

    def _score(self, state: _IdentityState, track: TrackOutput, frame_index: int, width: int | None, height: int | None) -> float | None:
        if not self._compatible(state, track):
            return None
        current = self._box(track)
        previous = state.bbox
        gap = max(1, frame_index - state.frame_index)
        image_diagonal = hypot(float(width or 1), float(height or 1))
        px_distance = hypot(self._center(current)[0] - self._center(previous)[0], self._center(current)[1] - self._center(previous)[1])
        normalized_distance = px_distance / max(1.0, image_diagonal * gap)
        if normalized_distance > self.max_center_distance:
            return None
        old_area, new_area = self._area(previous), self._area(current)
        size_ratio = max(old_area, new_area) / max(1.0, min(old_area, new_area))
        if size_ratio > self.max_size_ratio ** min(gap, 2):
            return None
        motion_score = max(0.0, 1.0 - normalized_distance / self.max_center_distance)
        size_score = max(0.0, 1.0 - abs(old_area - new_area) / max(old_area, new_area))
        overlap_score = self._iou(previous, current)
        class_score = 1.0 if int(state.class_id) == int(track.class_id) else 0.75
        return 0.45 * motion_score + 0.25 * size_score + 0.20 * overlap_score + 0.10 * class_score

    def update(self, tracks: list[TrackOutput], frame_index: int, *, image_width: int | None = None, image_height: int | None = None) -> list[TrackOutput]:
        current_raw = {int(track.metadata.get("raw_track_id", track.track_id)) for track in tracks}
        for raw_id, state in list(self._active.items()):
            if raw_id not in current_raw:
                self._lost[state.canonical_id] = state
                self._raw_to_canonical.pop(raw_id, None)
        self._active.clear()
        self._lost = {
            identity: state
            for identity, state in self._lost.items()
            if frame_index - state.frame_index <= self.reattach_window_frames
        }
        used_canonical: set[int] = set()
        output: list[TrackOutput] = []
        for track in tracks:
            raw_id = int(track.metadata.get("raw_track_id", track.track_id))
            canonical_id = self._raw_to_canonical.get(raw_id)
            status = "continued"
            confidence = 1.0
            gap = 0
            if canonical_id is None or canonical_id in used_canonical:
                candidates: list[tuple[float, int]] = []
                for identity, state in self._lost.items():
                    if identity in used_canonical:
                        continue
                    score = self._score(state, track, frame_index, image_width, image_height)
                    if score is not None:
                        candidates.append((score, identity))
                candidates.sort(reverse=True)
                if candidates and candidates[0][0] >= self.min_match_score:
                    second = candidates[1][0] if len(candidates) > 1 else 0.0
                    if candidates[0][0] - second >= self.ambiguity_margin:
                        canonical_id = candidates[0][1]
                        previous = self._lost.pop(canonical_id)
                        gap = frame_index - previous.frame_index
                        status = "reattached"
                        confidence = candidates[0][0]
                        self._diagnostics["reattached"] += 1
                    else:
                        canonical_id = None
                        self._diagnostics["ambiguous"] += 1
                if canonical_id is None:
                    canonical_id = max(self._next_id, raw_id)
                    while canonical_id in used_canonical or canonical_id in self._active or canonical_id in self._lost:
                        canonical_id += 1
                    self._next_id = canonical_id + 1
                    self._canonical_seq_by_id[canonical_id] = self._next_canonical_seq
                    self._next_canonical_seq += 1
                    status = "new"
                    self._diagnostics["new"] += 1
            else:
                self._diagnostics["continued"] += 1
            self._raw_to_canonical[raw_id] = canonical_id
            metadata = {
                **track.metadata,
                "raw_track_id": raw_id,
                "canonical_track_id": f"{self.session_id}:t{self._canonical_seq_by_id[canonical_id]}",
                "canonical_track_seq": self._canonical_seq_by_id[canonical_id],
                "identity_status": status,
                "identity_confidence": round(float(confidence), 4),
                "identity_gap_frames": gap,
                "session_id": self.session_id,
                "generation_id": self.generation_id,
                "persistent_object_id": self._persistent_bindings.get(canonical_id),
            }
            canonical_track = replace(track, track_id=canonical_id, metadata=metadata)
            state = _IdentityState(canonical_id, raw_id, frame_index, self._box(canonical_track), int(track.class_id), str(track.class_name))
            self._active[raw_id] = state
            used_canonical.add(canonical_id)
            output.append(canonical_track)
        return output
