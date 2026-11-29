import json

import numpy as np

from football_tracking.adaptive_tracking import semantic_queue
from football_tracking.data.schemas import BoundingBoxXYXY
from football_tracking.tracking.schemas import TrackOutput


def track(identifier, frame):
    return TrackOutput.from_xyxy(
        frame, "camera", identifier, BoundingBoxXYXY(20, 20, 120, 120), 0.8, 2, "car"
    )


def test_full_queue_does_not_cool_down_an_unserved_track(tmp_path):
    queue = semantic_queue.SemanticEventQueue(tmp_path, context_id="camera", max_pending_events=1)
    image = np.full((160, 160, 3), 127, np.uint8)
    first = queue.enqueue(frame=image, frame_index=1, track=track(1, 1), reason="unknown_track")
    assert (
        queue.enqueue(frame=image, frame_index=2, track=track(2, 2), reason="unknown_track") is None
    )
    first.unlink()
    second = queue.enqueue(frame=image, frame_index=3, track=track(2, 3), reason="unknown_track")
    assert second is not None  # No 90-frame penalty for waiting on GPU capacity.


def test_waiting_job_refreshes_images_without_restarting_ready_delay(tmp_path, monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(semantic_queue.time, "time", lambda: clock[0])
    queue = semantic_queue.SemanticEventQueue(
        tmp_path,
        context_id="camera",
        semantic_task={
            "evidence_context_fraction": 0,
            "max_evidence_images": 2,
            "evidence_collection_delay_seconds": 0.75,
        },
    )
    image = np.full((160, 160, 3), 127, np.uint8)
    first = queue.enqueue(frame=image, frame_index=1, track=track(1, 1), reason="unknown_track")
    original = json.loads(first.read_text())
    clock[0] += 1.0
    second = queue.enqueue(frame=image, frame_index=10, track=track(1, 10), reason="unknown_track")
    assert second is not None  # Refresh before the normal 90-frame interval.
    event = json.loads(second.read_text())
    assert event["created_unix_seconds"] == 101.0
    assert event["ready_after_unix_seconds"] == original["ready_after_unix_seconds"]
    assert 10 in event["evidence_frame_indices"]
