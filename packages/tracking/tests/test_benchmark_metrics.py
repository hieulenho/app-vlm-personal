from __future__ import annotations

from football_tracking.benchmarking.metrics_core import (
    evaluate_detections,
    evaluate_tracking_and_identity,
    evaluate_latency_resources,
    evaluate_semantics,
    expected_calibration_error,
)


def test_detection_counts_true_false_and_missing() -> None:
    result = evaluate_detections(
        [{"frame_id": 1, "bbox_xyxy": [0, 0, 10, 10], "parent_class": "car"}],
        [{"frame_id": 1, "bbox_xyxy": [0, 0, 10, 10], "parent_class": "car", "confidence": 1.0}, {"frame_id": 1, "bbox_xyxy": [20, 20, 30, 30], "parent_class": "car", "confidence": .2}],
    )
    assert (result["tp"], result["fp"], result["fn"]) == (1, 1, 0)


def test_tracking_identity_metrics_keep_raw_and_canonical_separate() -> None:
    result = evaluate_tracking_and_identity(
        [{"frame_id": 1, "bbox_xyxy": [0, 0, 10, 10], "ground_truth_track_id": "gt-1"}, {"frame_id": 2, "bbox_xyxy": [0, 0, 10, 10], "ground_truth_track_id": "gt-1"}],
        [{"frame_id": 1, "bbox_xyxy": [0, 0, 10, 10], "raw_track_id": 7, "canonical_track_id": "s:t1", "session_id": "s"}, {"frame_id": 2, "bbox_xyxy": [0, 0, 10, 10], "raw_track_id": 12, "canonical_track_id": "s:t1", "session_id": "s"}],
    )
    assert result["IDSW"] == 0
    assert result["reattach_attempts"] == 1
    assert result["persistent_id_contract_violations"] == 0


def test_semantic_unknown_and_missing_facet_are_distinct() -> None:
    result = evaluate_semantics(
        [{"parent_class": "unknown", "subtype": None, "primary_color": "unknown"}],
        [{"predicted_parent_class": "car", "predicted_subtype": "unknown", "predicted_primary_color": "unknown"}],
    )
    assert result["parent_class"]["unknown_false_accept_rate"] == 1.0
    assert result["subtype"]["status"] == "DATA_REQUIRED"


def test_calibration_includes_confidence_one() -> None:
    result = expected_calibration_error([{"confidence": 1.0, "correct": True}])
    assert result["ece"] == 0.0
    assert result["brier_score"] == 0.0


def test_latency_without_telemetry_is_explicitly_unavailable() -> None:
    result = evaluate_latency_resources(None)
    assert result["status"] == "not_measured"
    assert result["gpu_memory_mb"] is None
