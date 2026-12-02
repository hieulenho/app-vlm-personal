from __future__ import annotations

import numpy as np

from football_tracking.evidence import EvidenceHistory, EvidencePolicy


def frame(seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.integers(0, 255, (100, 120, 3), dtype=np.uint8)


def test_valid_crop_is_selected_and_serializable() -> None:
    history = EvidenceHistory(EvidencePolicy(min_frame_interval=2))
    record = history.offer(image=frame(), session_id="s", canonical_track_id="s:t1", raw_track_id=7, frame_id=1, bbox=[10, 10, 80, 80])
    assert record.evidence_status == "selected"
    assert record.to_dict()["schema_version"] == "evidence.v1"


def test_invalid_and_small_bbox_are_not_selected() -> None:
    history = EvidenceHistory()
    invalid = history.offer(image=frame(), session_id="s", canonical_track_id="s:t1", raw_track_id=1, frame_id=1, bbox=[5, 5, 5, 10])
    small = history.offer(image=frame(), session_id="s", canonical_track_id="s:t1", raw_track_id=1, frame_id=2, bbox=[1, 1, 3, 3])
    assert invalid.evidence_status == "invalid"
    assert small.evidence_status == "invalid"


def test_near_duplicate_and_temporal_interval_are_rejected() -> None:
    history = EvidenceHistory(EvidencePolicy(min_frame_interval=5))
    first = history.offer(image=frame(), session_id="s", canonical_track_id="s:t1", raw_track_id=1, frame_id=1, bbox=[10, 10, 80, 80])
    near = history.offer(image=frame(), session_id="s", canonical_track_id="s:t1", raw_track_id=1, frame_id=2, bbox=[10, 10, 80, 80])
    duplicate = history.offer(image=frame(), session_id="s", canonical_track_id="s:t1", raw_track_id=1, frame_id=10, bbox=[10, 10, 80, 80])
    assert first.evidence_status == "selected"
    assert near.evidence_status == "rejected"
    assert duplicate.evidence_status == "rejected"


def test_raw_id_change_keeps_canonical_history_and_reset_isolated() -> None:
    history = EvidenceHistory()
    history.offer(image=frame(1), session_id="s", canonical_track_id="s:t1", raw_track_id=1, frame_id=1, bbox=[10, 10, 80, 80])
    history.offer(image=frame(2), session_id="s", canonical_track_id="s:t1", raw_track_id=2, frame_id=20, bbox=[10, 10, 80, 80])
    assert history.records("s", "s:t1")
    history.reset("other")
    assert history.records("s", "s:t1")
    history.reset("s")
    assert not history.records("s", "s:t1")
