"""Ownership regressions for producer refreshes concurrent with worker claims."""

import json
import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

import numpy as np

from football_tracking.adaptive_tracking import semantic_queue
from football_tracking.data.schemas import BoundingBoxXYXY
from football_tracking.tracking.schemas import TrackOutput


def fixture(tmp_path, monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(semantic_queue.time, "time", lambda: clock[0])
    queue = semantic_queue.SemanticEventQueue(
        tmp_path / "queue",
        context_id="camera",
        semantic_task={
            "label_mode": "closed",
            "allowed_labels": ["car", "unknown"],
            "evidence_context_fraction": 0,
        },
    )
    image = np.full((160, 160, 3), 127, np.uint8)
    config = tmp_path / "vlm.yaml"
    config.write_text(
        """
input:
  source_video: placeholder.mp4
  tracks: placeholder.txt
output:
  dir: outputs/test
sampling:
  max_keyframes: 1
  max_tracks: 0
  max_crops_per_track: 1
  max_model_images: 1
model:
  model_id: Qwen/Qwen3-VL-4B-Instruct
  quantization: 8bit
prompt:
  output_schema: dynamic
runtime:
  overwrite: true
""",
        encoding="utf-8",
    )

    def enqueue(identifier, frame):
        track = TrackOutput.from_xyxy(
            frame,
            "camera",
            identifier,
            BoundingBoxXYXY(20, 20, 120, 120),
            0.8,
            2,
            "car",
        )
        return queue.enqueue(frame=image, frame_index=frame, track=track, reason="unknown_track")

    def run(runner):
        return semantic_queue.process_semantic_queue(
            queue_dir=queue.root,
            vlm_config_path=config,
            semantic_output=tmp_path / "cache.json",
            memory_path=tmp_path / "memory.json",
            max_events=1,
            runner=runner,
        )

    return queue, clock, enqueue, run


def answer(jobs):
    rows = []
    for job in jobs:
        identifier = int(job["batch_id"].rsplit("_t", 1)[1])
        frame = int(job["batch_id"].split("_", 1)[0][1:])
        rows.append(
            {
                "batch_id": job["batch_id"],
                "answer": json.dumps(
                    {
                        "track_predictions": [
                            {
                                "track_id": identifier,
                                "class_label": "car",
                                "confidence": 0.95,
                                "evidence_frames": [frame],
                            }
                        ],
                    }
                ),
            }
        )
    return {"batches": rows}


def test_worker_claim_serializes_competing_refresh_and_preserves_new_jobs(tmp_path, monkeypatch):
    queue, clock, enqueue, run = fixture(tmp_path, monkeypatch)
    old = enqueue(7, 1)
    clock[0] = 101.0
    original_replace = semantic_queue._replace_file_with_retry
    attempted_refresh = []

    def competing_replace(source, target, **kwargs):
        if source == old and target.parent == queue.processing_dir:
            # The producer has already read this pending path. Attempt its
            # refresh in the worker's claim window, before the OS rename.
            attempted_refresh.append(enqueue(7, 101))
        return original_replace(source, target, **kwargs)

    monkeypatch.setattr(semantic_queue, "_replace_file_with_retry", competing_replace)
    new_pending = []

    def runner(_config, jobs):
        assert jobs[0]["batch_id"] == old.stem
        assert (queue.processing_dir / old.name).is_file()
        # The directory scan is cached, but a disappeared pending path must
        # force a scan so the same ID cannot be republished during inference.
        assert enqueue(7, 102) is None
        new_pending.append(enqueue(8, 102))
        return answer(jobs)

    result = run(runner)
    assert attempted_refresh == [None]
    assert result["processed_event_count"] == 1
    assert (queue.processed_dir / old.name).is_file()
    assert not list(queue.processing_dir.glob("*.json"))
    assert new_pending[0].is_file()  # Completing an older claim cannot delete it.
    assert json.loads(new_pending[0].read_text())["track_id"] == 8


def test_producer_withdrawal_defers_worker_claim_until_new_payload_exists(tmp_path, monkeypatch):
    queue, clock, enqueue, run = fixture(tmp_path, monkeypatch)
    old = enqueue(7, 1)
    clock[0] = 101.0
    original_replace = semantic_queue._replace_file_with_retry
    competing_results = []

    def competing_replace(source, target, **kwargs):
        if source == old and target.parent.name == "superseded":
            # The worker must not claim the source while a producer retires it.
            competing_results.append(
                run(
                    lambda *_args: (_ for _ in ()).throw(
                        AssertionError("A locked transition must never enter inference")
                    )
                )
            )
        return original_replace(source, target, **kwargs)

    monkeypatch.setattr(semantic_queue, "_replace_file_with_retry", competing_replace)
    refreshed = enqueue(7, 101)
    assert refreshed is not None and refreshed.is_file()
    assert competing_results[0]["processed_event_count"] == 0
    seen = []

    def runner(_config, jobs):
        seen.extend(job["batch_id"] for job in jobs)
        return answer(jobs)

    assert run(runner)["processed_event_count"] == 1
    assert seen == [refreshed.stem]
    assert not old.exists()
    assert not (queue.processed_dir / old.name).exists()
    assert (queue.processed_dir / refreshed.name).is_file()


def test_os_claim_lock_is_shared_and_released_when_process_dies(tmp_path):
    pending = tmp_path / "f000000001_t0000007.json"
    pending.write_text("{}", encoding="utf-8")
    with semantic_queue._pending_event_lock(pending) as first:
        assert first
        with semantic_queue._pending_event_lock(pending) as second:
            assert not second
    native_root = Path(semantic_queue.__file__).resolve().parents[2]
    environment = {**os.environ, "PYTHONPATH": str(native_root)}
    program = """
import os, sys
from pathlib import Path
from football_tracking.adaptive_tracking.semantic_queue import _pending_event_lock
with _pending_event_lock(Path(sys.argv[1])) as acquired:
    if not acquired:
        raise RuntimeError('Child could not acquire the released lock')
    os._exit(0)
"""
    subprocess.run(
        [sys.executable, "-c", program, str(pending)],
        env=environment,
        check=True,
        timeout=30,
        capture_output=True,
        text=True,
    )
    with semantic_queue._pending_event_lock(pending) as after_crash:
        assert after_crash  # Stable lock file remains; OS lock has been released.


def test_worker_winning_before_producer_lock_does_not_publish_duplicate_id(tmp_path, monkeypatch):
    queue, clock, enqueue, _run = fixture(tmp_path, monkeypatch)
    old = enqueue(7, 1)
    clock[0] = 101.0
    # Freeze the directory-cache clock. A vanished pending path has to force
    # ownership refresh rather than relying on the 250 ms rescan timer.
    monkeypatch.setattr(semantic_queue.time, "monotonic", lambda: 100.0)
    queue._processing_refresh_seconds = 100.0
    original_lock = semantic_queue._pending_event_lock
    moved = []

    @contextmanager
    def worker_wins_before_lock(path):
        if path == old and not moved:
            moved.append(old.replace(queue.processing_dir / old.name))
        with original_lock(path) as acquired:
            yield acquired

    monkeypatch.setattr(semantic_queue, "_pending_event_lock", worker_wins_before_lock)
    assert enqueue(7, 101) is None
    assert moved[0].is_file()
    assert enqueue(7, 102) is None
    assert not list(queue.pending_dir.glob("*.json"))
