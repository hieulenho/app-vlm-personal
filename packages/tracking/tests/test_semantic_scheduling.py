"""Admission tests for active clear targets, independent refreshes and source pixels."""

import json

import numpy as np

from football_tracking.adaptive_tracking import semantic_queue
from football_tracking.adaptive_tracking.semantic_fusion import TrackSemanticEvidence
from football_tracking.data.schemas import BoundingBoxXYXY
from football_tracking.tracking.schemas import TrackOutput


def track(identifier, frame=1, width=80, height=80, confidence=0.8):
    return TrackOutput.from_xyxy(
        frame,
        "camera",
        identifier,
        BoundingBoxXYXY(10, 10, 10 + width, 10 + height),
        confidence,
        2,
        "car",
    )


def image():
    return np.random.default_rng(19).integers(30, 220, (180, 240, 3), dtype=np.uint8)


def test_new_clear_track_precedes_old_small_track_without_unbounded_age_bias(tmp_path):
    queue = semantic_queue.SemanticEventQueue(tmp_path, context_id="camera")
    old_small, new_clear = track(1, width=15, height=16), track(20, width=100, height=80)
    candidates, refreshes = queue.rank_current_work(
        [old_small, new_clear],
        frame_index=1000,
        first_seen={1: 1, 20: 985},
        accepted_track_ids=set(),
        image_width=240,
        image_height=180,
    )
    assert [row.track_id for row in candidates] == [20, 1]
    assert refreshes == []


def test_wait_bonus_gives_eligible_older_track_a_turn_before_similar_new_arrivals(tmp_path):
    queue = semantic_queue.SemanticEventQueue(tmp_path, context_id="camera")
    older, newer = track(5, width=64, height=64), track(8, width=96, height=96)
    candidates, _ = queue.rank_current_work(
        [newer, older],
        frame_index=100,
        first_seen={5: 1, 8: 100},
        accepted_track_ids=set(),
        image_width=240,
        image_height=180,
    )
    assert candidates[0].track_id == 5


def test_four_new_objects_enter_while_old_pending_images_keep_refreshing(tmp_path, monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(semantic_queue.time, "time", lambda: clock[0])
    queue = semantic_queue.SemanticEventQueue(
        tmp_path,
        context_id="camera",
        max_pending_events=8,
        semantic_task={
            "enable_fine_labels": True,
            "evidence_context_fraction": 0,
            "max_evidence_images": 2,
        },
    )
    frame = image()
    old = [track(i, width=20, height=20) for i in range(1, 5)]
    fresh = [track(i) for i in range(100, 104)]
    for candidate in old:
        queue.enqueue(frame=frame, frame_index=1, track=candidate, reason="unknown_track")
    admitted = set()
    refreshed = 0
    for offset in range(4):
        frame_index = 20 + offset
        clock[0] = 101.0 + offset
        initial, refresh = queue.rank_current_work(
            old + fresh,
            frame_index=frame_index,
            first_seen={**{i: 1 for i in range(1, 5)}, **{i: 15 for i in range(100, 104)}},
            accepted_track_ids=set(),
            image_width=240,
            image_height=180,
        )
        for candidates in (initial, refresh):
            for candidate in candidates:
                event = queue.enqueue(
                    frame=frame, frame_index=frame_index, track=candidate, reason="unknown_track"
                )
                if event is not None:
                    if candidate.track_id >= 100:
                        admitted.add(candidate.track_id)
                    else:
                        refreshed += 1
                    break  # Each pool has one write per frame, never an unbounded drain.
    assert admitted == {100, 101, 102, 103}
    assert refreshed == 4
    assert queue.pending_count == 8


def test_clear_fine_view_waits_until_a_second_independent_image_is_available(tmp_path, monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(semantic_queue.time, "time", lambda: clock[0])
    queue = semantic_queue.SemanticEventQueue(
        tmp_path,
        context_id="camera",
        semantic_task={
            "enable_fine_labels": True,
            "evidence_context_fraction": 0,
            "max_evidence_images": 2,
            "evidence_interval_frames": 12,
            "evidence_collection_delay_seconds": 0.75,
        },
    )
    path = queue.enqueue(frame=image(), frame_index=1, track=track(7), reason="unknown_track")
    event = json.loads(path.read_text())
    assert event["crop_quality"]["fine_eligible"] is True
    assert len(event["evidence"]) == 1
    assert event["ready_after_unix_seconds"] == 100.75
    clock[0] = 100.4
    second = queue.enqueue(
        frame=image(), frame_index=13, track=track(7, frame=13), reason="unknown_track"
    )
    event = json.loads(second.read_text())
    assert set(event["evidence_frame_indices"]) == {1, 13}
    assert event["ready_after_unix_seconds"] == 100.4


def test_base_only_task_may_use_the_first_clear_view_immediately(tmp_path, monkeypatch):
    monkeypatch.setattr(semantic_queue.time, "time", lambda: 100.0)
    queue = semantic_queue.SemanticEventQueue(
        tmp_path,
        context_id="camera",
        semantic_task={
            "enable_fine_labels": False,
            "evidence_context_fraction": 0,
            "max_evidence_images": 2,
            "evidence_collection_delay_seconds": 0.75,
        },
    )
    path = queue.enqueue(frame=image(), frame_index=1, track=track(7), reason="unknown_track")
    event = json.loads(path.read_text())
    assert len(event["evidence"]) == 1
    assert event["ready_after_unix_seconds"] == 100.0


def test_fine_eligibility_uses_original_pixels_even_if_model_image_is_enlarged():
    tiny = track(7, width=20, height=17)
    quality = semantic_queue._crop_quality(
        image(),
        np.full((256, 256, 3), 127, np.uint8),
        tiny,
        (0, 0, 256, 256),
    )
    assert quality["source_width"] == 20
    assert quality["source_height"] == 17
    assert quality["fine_eligible"] is False
    assert quality["fine_eligibility_reason"] == "insufficient_source_pixels"


def test_tiny_crop_only_gates_fine_subtype_and_preserves_model_base_color_and_score():
    evidence = TrackSemanticEvidence(
        track_id=7,
        class_label="car",
        confidence=0.91,
        source="qwen",
        fine_label="SUV",
        fine_confidence=0.95,
        fine_label_type="subtype",
        attributes={"color": "blue"},
        evidence_frames=(1,),
    )
    event = {
        "crop_quality": {"fine_eligible": False},
        "semantic_task": {
            "enable_fine_labels": True,
            "label_mode": "closed",
            "allowed_labels": ["car"],
            "fine_label_taxonomy": {"car": ["SUV", "sedan"]},
            "attributes": ["color"],
        },
    }
    [result] = semantic_queue._enforce_event_taxonomy([evidence], event)
    assert (result.class_label, result.confidence) == ("car", 0.91)
    assert result.attributes == {"color": "blue"}
    assert (result.fine_label, result.fine_confidence) == ("unknown", 0.0)
    assert "insufficient_source_pixels" in result.evidence


def test_rejected_blurry_frame_does_not_delay_a_clear_next_frame(tmp_path, monkeypatch):
    queue = semantic_queue.SemanticEventQueue(
        tmp_path,
        context_id="camera",
        semantic_task={"minimum_crop_quality": 0.7},
    )
    original = semantic_queue._crop_quality
    monkeypatch.setattr(semantic_queue, "_crop_quality", lambda *_args: {"score": 0.1})
    assert (
        queue.enqueue(frame=image(), frame_index=1, track=track(7), reason="unknown_track") is None
    )
    monkeypatch.setattr(semantic_queue, "_crop_quality", original)
    assert (
        queue.enqueue(frame=image(), frame_index=2, track=track(7), reason="unknown_track")
        is not None
    )


def test_expired_unprocessed_job_does_not_delay_a_returning_track(tmp_path, monkeypatch):
    monkeypatch.setattr(semantic_queue.time, "time", lambda: 100.0)
    queue = semantic_queue.SemanticEventQueue(tmp_path, context_id="camera")
    first = queue.enqueue(frame=image(), frame_index=1, track=track(7), reason="unknown_track")
    expired = tmp_path / "expired"
    expired.mkdir()
    first.replace(expired / first.name)
    returned = queue.enqueue(frame=image(), frame_index=2, track=track(7), reason="unknown_track")
    assert returned is not None
    assert json.loads(returned.read_text())["frame_index"] == 2


def test_processing_claim_is_still_protected_from_return_retry(tmp_path):
    queue = semantic_queue.SemanticEventQueue(tmp_path, context_id="camera")
    first = queue.enqueue(frame=image(), frame_index=1, track=track(7), reason="unknown_track")
    first.replace(queue.processing_dir / first.name)
    assert (
        queue.enqueue(frame=image(), frame_index=2, track=track(7), reason="unknown_track") is None
    )
    assert not list(queue.pending_dir.glob("*.json"))


def test_rank_scan_preserves_retry_for_a_returning_expired_track(tmp_path, monkeypatch):
    monkeypatch.setattr(semantic_queue.time, "time", lambda: 100.0)
    queue = semantic_queue.SemanticEventQueue(tmp_path, context_id="camera")
    first = queue.enqueue(frame=image(), frame_index=1, track=track(7), reason="unknown_track")
    expired = tmp_path / "expired"
    expired.mkdir()
    first.replace(expired / first.name)
    initial, _ = queue.rank_current_work(
        [track(7)],
        frame_index=2,
        first_seen={7: 1},
        accepted_track_ids=set(),
        image_width=240,
        image_height=180,
    )
    assert len(initial) == 1
    assert (
        queue.enqueue(frame=image(), frame_index=2, track=initial[0], reason="unknown_track")
        is not None
    )


def test_colour_and_base_only_labels_retry_without_long_subtype_cooldown():
    from football_tracking.adaptive_tracking.realtime import _semantic_refresh_multiplier

    candidate = track(7)
    semantic = {
        "class_label": "car",
        "display_label": "white car",
        "fine_label": "unknown",
        "fine_accepted": False,
        "attributes": {"color": "white"},
    }
    assert _semantic_refresh_multiplier(candidate, semantic) == 1
    # A later cache rewrite may omit detector_class_name, while fast display
    # already includes colour. The coarse response still needs refinement.
    from dataclasses import replace

    candidate = replace(candidate, class_name="white car")
    semantic["display_label"] = "car"
    assert _semantic_refresh_multiplier(candidate, semantic) == 1
    semantic.update(class_label="van", display_label="van")
    assert _semantic_refresh_multiplier(candidate, semantic) == 1


def test_only_an_accepted_specific_subtype_uses_long_refresh_interval():
    from football_tracking.adaptive_tracking.realtime import _semantic_refresh_multiplier

    candidate = track(7)
    semantic = {
        "class_label": "car",
        "display_label": "car > SUV",
        "fine_label": "SUV",
        "fine_accepted": True,
    }
    assert _semantic_refresh_multiplier(candidate, semantic) == 20
    semantic["fine_accepted"] = False
    assert _semantic_refresh_multiplier(candidate, semantic) == 1
    semantic.update(fine_accepted=True, fine_label="car")
    assert _semantic_refresh_multiplier(candidate, semantic) == 1


def test_unserved_current_object_keeps_priority_over_coarse_label_refinement(tmp_path):
    queue = semantic_queue.SemanticEventQueue(tmp_path, context_id="camera")
    refinement, unserved = track(1, width=150, height=120), track(9, width=64, height=64)
    initial, _ = queue.rank_current_work(
        [refinement, unserved],
        frame_index=500,
        first_seen={1: 1, 9: 485},
        accepted_track_ids={1},
        image_width=240,
        image_height=180,
    )
    assert initial[0].track_id == 9
    assert semantic_queue._event_priority("periodic_refresh", 1.0, 1.0) < (
        semantic_queue._event_priority("unknown_track", 0.5, 0.5)
    )


def _refresh_panel(
    tmp_path, monkeypatch, first_size, latest_size, *, max_views=2, legacy_first=False
):
    clock = [100.0]
    monkeypatch.setattr(semantic_queue.time, "time", lambda: clock[0])
    task = {
        "enable_fine_labels": True,
        "evidence_context_fraction": 0,
        "max_evidence_images": max_views,
        "label_mode": "closed",
        "allowed_labels": ["car", "unknown"],
        "attributes": ["color"],
        "fine_label_taxonomy": {"car": ["SUV", "sedan"]},
    }
    queue = semantic_queue.SemanticEventQueue(tmp_path, context_id="camera", semantic_task=task)
    first = queue.enqueue(
        frame=image(),
        frame_index=1,
        track=track(7, width=first_size[0], height=first_size[1]),
        reason="unknown_track",
    )
    original = json.loads(first.read_text())
    if legacy_first:
        for row in original["evidence"]:
            for key in (
                "source_width",
                "source_height",
                "source_short_side",
                "source_long_side",
                "fine_eligible",
            ):
                row.pop(key, None)
        first.write_text(json.dumps(original), encoding="utf-8")
    # Restore from the actual saved event rather than retaining the in-memory
    # evidence list. Source metadata must survive a producer restart.
    queue = semantic_queue.SemanticEventQueue(tmp_path, context_id="camera", semantic_task=task)
    clock[0] = 101.0
    latest = queue.enqueue(
        frame=image(),
        frame_index=10,
        track=track(7, width=latest_size[0], height=latest_size[1]),
        reason="unknown_track",
    )
    assert latest is not None
    return original, json.loads(latest.read_text())


def _subtype_answer(event):
    row = TrackSemanticEvidence(
        track_id=7,
        class_label="car",
        confidence=0.91,
        source="qwen",
        fine_label="SUV",
        fine_confidence=0.95,
        fine_label_type="subtype",
        attributes={"color": "blue"},
        evidence_frames=(1, 10),
    )
    return semantic_queue._enforce_event_taxonomy([row], event)[0]


def test_selected_old_good_view_keeps_fine_eligibility_when_latest_is_tiny(tmp_path, monkeypatch):
    original, event = _refresh_panel(tmp_path, monkeypatch, (80, 80), (20, 20))
    quality = event["crop_quality"]
    assert quality["latest_fine_eligible"] is False
    assert quality["panel_fine_eligible"] is True
    assert quality["fine_eligible"] is True
    assert quality["source_width"] == quality["source_height"] == 20
    assert quality["score"] != original["crop_quality"]["score"]
    assert quality["fine_eligibility_reason"] is None
    assert quality["latest_fine_eligibility_reason"] == "insufficient_source_pixels"
    assert [
        (row["source_width"], row["source_height"], row["fine_eligible"])
        for row in event["evidence"]
    ] == [(80, 80, True), (20, 20, False)]
    result = _subtype_answer(event)
    assert (result.fine_label, result.fine_confidence) == ("suv", 0.95)
    assert (result.class_label, result.confidence, result.attributes) == (
        "car",
        0.91,
        {"color": "blue"},
    )


def test_all_selected_tiny_views_gate_only_subtype(tmp_path, monkeypatch):
    _original, event = _refresh_panel(tmp_path, monkeypatch, (20, 20), (18, 20))
    assert event["crop_quality"]["fine_eligible"] is False
    assert event["crop_quality"]["panel_fine_eligible"] is False
    assert all(row["fine_eligible"] is False for row in event["evidence"])
    result = _subtype_answer(event)
    assert (result.fine_label, result.fine_confidence) == ("unknown", 0.0)
    assert (result.class_label, result.confidence, result.attributes) == (
        "car",
        0.91,
        {"color": "blue"},
    )


def test_good_view_that_is_not_selected_cannot_enable_latest_tiny_panel(tmp_path, monkeypatch):
    _original, event = _refresh_panel(tmp_path, monkeypatch, (80, 80), (20, 20), max_views=1)
    assert [row["frame_index"] for row in event["evidence"]] == [10]
    assert event["crop_quality"]["fine_eligible"] is False
    assert _subtype_answer(event).fine_label == "unknown"


def test_legacy_view_without_pixel_metadata_cannot_invent_fine_eligibility(tmp_path, monkeypatch):
    _original, event = _refresh_panel(tmp_path, monkeypatch, (80, 80), (20, 20), legacy_first=True)
    assert "fine_eligible" not in event["evidence"][0]
    assert event["crop_quality"]["fine_eligible"] is False
    assert _subtype_answer(event).fine_label == "unknown"


def test_known_current_good_view_is_sufficient_with_legacy_unknown_view(tmp_path, monkeypatch):
    _original, event = _refresh_panel(tmp_path, monkeypatch, (20, 20), (80, 80), legacy_first=True)
    assert "source_width" not in event["evidence"][0]
    assert event["crop_quality"]["latest_fine_eligible"] is True
    assert event["crop_quality"]["panel_fine_eligible"] is True
    assert _subtype_answer(event).fine_label == "suv"


def test_two_selected_views_can_pass_the_unchanged_fine_fusion_gate(tmp_path, monkeypatch):
    from pathlib import Path

    _original, event = _refresh_panel(tmp_path, monkeypatch, (80, 80), (80, 80))
    assert len(set(event["evidence_frame_indices"])) == 2
    config = (
        Path(semantic_queue.__file__).resolve().parents[3] / "configs/semantics/dynamic_track.yaml"
    )

    def runner(_config, jobs):
        return {
            "batches": [
                {
                    "batch_id": jobs[0]["batch_id"],
                    "answer": json.dumps(
                        {
                            "track_predictions": [
                                {
                                    "track_id": 7,
                                    "class_label": "car",
                                    "confidence": 0.95,
                                    "fine_label": "SUV",
                                    "fine_confidence": 0.95,
                                    "fine_label_type": "subtype",
                                    "attributes": {"color": "blue"},
                                    "evidence_frames": event["evidence_frame_indices"],
                                }
                            ],
                        }
                    ),
                }
            ]
        }

    semantic_queue.process_semantic_queue(
        queue_dir=tmp_path,
        vlm_config_path=config,
        semantic_output=tmp_path / "cache.json",
        memory_path=tmp_path / "memory.json",
        runner=runner,
    )
    result = json.loads((tmp_path / "cache.json").read_text())
    [semantic] = result["tracks"]
    assert semantic["accepted"] is True
    assert semantic["fine_accepted"] is True
    assert semantic["fine_independent_evidence_frames"] == 2
    assert semantic["fine_label"] == "suv"
