"""Inference data shared by HTTP exports and frame rendering."""

from dataclasses import replace


def display_label(row: dict) -> str:
    metadata = row.get("metadata", {})
    status = metadata.get("semantic_status", row.get("semantic_status", "base"))
    label = row.get("display_label") or row.get("class_name", "object")
    if status == "accepted":
        return str(metadata.get("semantic_deep_label") or str(label).rsplit("|", 1)[-1]).strip()
    return str(label).strip()


def normalize_tracks(rows: list[dict]) -> list[dict]:
    """Preserve raw detector data and expose VLM data as separate fields."""
    result = []
    for row in rows:
        metadata = row.get("metadata", {})
        detector_label = metadata.get("base_detector_class_name", metadata.get("detector_class_name", row["class_name"]))
        source = ("qwen" if metadata.get("semantic_status") == "accepted" else
                  "yoloe" if metadata.get("fast_semantic_label") else
                  "visual" if metadata.get("fast_visual_color") else "yolo")
        frame = row.get("frame_index", 0)
        result.append({
            "track_id": row["track_id"], "bbox": row["bbox_xyxy"],
            "class_id": metadata.get("base_detector_class_id", row["class_id"]), "class_name": detector_label,
            "detector_label": detector_label, "display_label": display_label(row),
            "label_source": source,
            "proposal_confidence": metadata.get("fast_semantic_confidence"),
            "confidence": row.get("confidence"), "frame_id": frame,
            "first_seen_frame": metadata.get("web_first_seen_frame", 0),
            "first_seen_frame_recorded": bool(metadata.get("web_first_seen_frame")),
            "last_seen_frame": frame,
            "semantic_status": metadata.get("semantic_status", "base"),
            "semantic_confidence": metadata.get("semantic_confidence"),
            "fine_label": metadata.get("semantic_fine_label"),
            "fine_confidence": metadata.get("semantic_fine_confidence"),
            "fine_accepted": metadata.get("semantic_fine_accepted"),
            "attributes": metadata.get("semantic_attributes", {}),
        })
    return result


def merge_semantic_cache(rows: list[dict], cache: dict) -> list[dict]:
    """Publish late Qwen results even after the source has reached its last frame."""
    labels = {int(row["track_id"]): row for row in cache.get("tracks", [])}
    for row in rows:
        semantic = labels.get(row["track_id"])
        if semantic is None:
            continue
        base = str(semantic.get("class_label") or "unknown")
        fine = str(semantic.get("fine_label") or "unknown")
        label = fine if semantic.get("fine_accepted") and fine.lower() != "unknown" else base
        label = "SUV" if label.lower() == "suv" else label
        attributes = semantic.get("attributes") or {}
        color = str(attributes.get("color") or "").strip()
        if color and color.lower() != "unknown" and not label.lower().startswith(color.lower() + " "):
            label = f"{color} {label}"
        row.update(display_label=label if semantic.get("accepted") else "unknown",
                   label_source="qwen" if semantic.get("accepted") else row.get("label_source", "yolo"),
                   semantic_status="accepted" if semantic.get("accepted") else "unknown",
                   semantic_confidence=semantic.get("confidence"), fine_label=fine,
                   fine_confidence=semantic.get("fine_confidence"), fine_accepted=semantic.get("fine_accepted"),
                   attributes=attributes)
    return rows


def tracks_for_display(tracks):
    """Show the accepted label and its score without mutating detector records."""
    return [replace(track, class_name=display_label(track.to_dict()),
                    confidence=track.metadata.get("semantic_confidence", track.confidence)
                    if track.metadata.get("semantic_status") == "accepted" else track.confidence)
            for track in tracks]
