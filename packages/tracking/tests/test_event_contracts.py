from __future__ import annotations

import pytest

from football_tracking.contracts import (
    DECISION_SCHEMA_VERSION,
    DETECTION_SCHEMA_VERSION,
    SEMANTIC_EVIDENCE_SCHEMA_VERSION,
    SEMANTIC_LABEL_SCHEMA_VERSION,
    TRACK_SCHEMA_VERSION,
    ContractError,
    DecisionEvent,
    DetectionEvent,
    EventStatus,
    SemanticEvidence,
    SemanticLabel,
    TrackEvent,
)


def common(kind: str) -> dict[str, object]:
    return {
        "session_id": "session-a",
        "frame_id": 1,
        "provider": "test-provider",
        "model_id": "test-model",
        "model_version": "2026.12",
        "taxonomy_version": "traffic.v1",
        "prompt_version": "prompt.v1",
        "canonical_track_id": "session-a:t1",
        "evidence_refs": ("evidence-1",),
        "confidence": 0.9,
        "uncertainty": 0.1,
    }


def test_each_event_has_explicit_schema_version() -> None:
    detection = DetectionEvent(
        session_id="session-a", frame_id=1, detection_id="d1", bbox_xyxy=(0, 0, 10, 10),
        confidence=.9, class_id=2, class_name="car", provider="yolo", model_id="m",
        model_version="1", taxonomy_version="traffic.v1",
    )
    track = TrackEvent(
        session_id="session-a", frame_id=1, raw_track_id=7, canonical_track_id="session-a:t1",
        bbox_xyxy=(0, 0, 10, 10), class_id=2, class_name="car", provider="tracker",
        model_id="tracker", model_version="1", taxonomy_version="traffic.v1",
    )
    evidence = SemanticEvidence(**common("evidence"), status=EventStatus.CANDIDATE)
    label = SemanticLabel(**common("label"), label_revision=1, status=EventStatus.CANDIDATE, label="car")
    decision = DecisionEvent(**common("decision"), status=EventStatus.UNKNOWN)
    assert detection.to_dict()["schema_version"] == DETECTION_SCHEMA_VERSION
    assert track.to_dict()["schema_version"] == TRACK_SCHEMA_VERSION
    assert evidence.to_dict()["schema_version"] == SEMANTIC_EVIDENCE_SCHEMA_VERSION
    assert label.to_dict()["schema_version"] == SEMANTIC_LABEL_SCHEMA_VERSION
    assert decision.to_dict()["schema_version"] == DECISION_SCHEMA_VERSION


def test_verified_requires_evidence_and_unknown_is_valid() -> None:
    with pytest.raises(ContractError):
        SemanticLabel(**{**common("label"), "evidence_refs": (), "label_revision": 1,
                          "status": EventStatus.VERIFIED, "label": "car"})
    result = SemanticLabel(**{**common("label"), "evidence_refs": (), "label_revision": 1,
                              "status": EventStatus.UNKNOWN, "label": "unknown"})
    assert result.status is EventStatus.UNKNOWN


def test_identity_fields_are_separate() -> None:
    track = TrackEvent(
        session_id="session-a", frame_id=1, raw_track_id=12, canonical_track_id="session-a:t1",
        bbox_xyxy=(0, 0, 10, 10), class_id=2, class_name="car", provider="tracker",
        model_id="tracker", model_version="1", taxonomy_version="traffic.v1",
    )
    assert track.raw_track_id != 1
    assert track.persistent_object_id is None
    with pytest.raises(ContractError):
        TrackEvent(
            session_id="session-a", frame_id=1, raw_track_id=1, canonical_track_id="session-a:t1",
            persistent_object_id="session-a:t1", bbox_xyxy=(0, 0, 10, 10), class_id=2,
            class_name="car", provider="tracker", model_id="tracker", model_version="1",
            taxonomy_version="traffic.v1",
        )
