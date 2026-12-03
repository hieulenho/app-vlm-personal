"""Additive adapter between versioned events and the legacy UI payload."""

from __future__ import annotations

from typing import Any


_LEGACY_STATUS = {
    "verified": "accepted",
    "pending": "pending",
    "candidate": "waiting",
    "rejected": "unknown",
    "unknown": "unknown",
    "stale": "unknown",
}


def legacy_semantic_status(status: str | None, *, semantic_enabled: bool = True) -> str:
    if not semantic_enabled:
        return "base"
    return _LEGACY_STATUS.get(str(status or "unknown"), "unknown")


def adapt_track_row(row: dict[str, Any], *, semantic_enabled: bool = True) -> dict[str, Any]:
    """Preserve existing UI keys while exposing explicit identity/provenance fields."""
    metadata = dict(row.get("metadata") or {})
    status = str(row.get("semantic_state", row.get("status", "unknown")))
    legacy_status = legacy_semantic_status(status, semantic_enabled=semantic_enabled)
    canonical = str(row.get("canonical_track_id") or metadata.get("canonical_track_id") or row.get("track_id", ""))
    result = dict(row)
    result.update(
        {
            "track_id": int(row.get("track_id", 0)),
            "raw_track_id": int(row.get("raw_track_id", metadata.get("raw_track_id", row.get("track_id", 0)))),
            "canonical_track_id": canonical,
            "persistent_object_id": row.get("persistent_object_id", metadata.get("persistent_object_id")),
            "identity_status": row.get("identity_status", metadata.get("identity_status", "continued")),
            "identity_confidence": float(row.get("identity_confidence", metadata.get("identity_confidence", 1.0))),
            "semantic_state": status,
            "semantic_status": legacy_status,
            "decision_status": row.get("decision_status", row.get("decision_state")),
            "decision_action": row.get("decision_action"),
            "decision_reason_codes": list(row.get("decision_reason_codes") or []),
            "decision_policy_version": row.get("decision_policy_version"),
            "decision_event": row.get("decision_event"),
        }
    )
    # Never let an unverified state retain a legacy accepted flag.
    result["accepted"] = legacy_status == "accepted"
    return result


def adapt_frame_result(result: dict[str, Any], *, semantic_enabled: bool = True) -> dict[str, Any]:
    adapted = dict(result)
    adapted["detections"] = [adapt_track_row(row, semantic_enabled=semantic_enabled) for row in result.get("detections", [])]
    adapted["all_tracks"] = [adapt_track_row(row, semantic_enabled=semantic_enabled) for row in result.get("all_tracks", [])]
    adapted.setdefault("schema_version", "vlm.split.v1")
    adapted.setdefault("session_id", "default")
    adapted.setdefault("generation_id", 0)
    return adapted
