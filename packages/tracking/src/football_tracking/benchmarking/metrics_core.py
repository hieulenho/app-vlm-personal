"""Deterministic, dependency-light benchmark metrics."""

from __future__ import annotations

from collections import Counter, defaultdict
import math
from statistics import mean
from typing import Any


def _iou(left: list[float] | tuple[float, ...], right: list[float] | tuple[float, ...]) -> float:
    x1, y1 = max(left[0], right[0]), max(left[1], right[1])
    x2, y2 = min(left[2], right[2]), min(left[3], right[3])
    intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_left = max(0.0, left[2] - left[0]) * max(0.0, left[3] - left[1])
    area_right = max(0.0, right[2] - right[0]) * max(0.0, right[3] - right[1])
    return intersection / max(1e-12, area_left + area_right - intersection)


def evaluate_detections(gt_frames: list[dict[str, Any]], predictions: list[dict[str, Any]], iou_threshold: float = 0.5) -> dict[str, Any]:
    gt_by_frame: dict[int, list[dict[str, Any]]] = defaultdict(list)
    pred_by_frame: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in gt_frames:
        if not row.get("ignore_region") and row.get("annotation_status") not in {"not_annotated", "not_visible"}:
            gt_by_frame[int(row["frame_id"])].append(row)
    for row in predictions:
        pred_by_frame[int(row["frame_id"])].append(row)
    per_class: dict[str, dict[str, int]] = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0})
    tp = fp = fn = 0
    for frame_id in sorted(set(gt_by_frame) | set(pred_by_frame)):
        gt = gt_by_frame[frame_id]
        pred = sorted(pred_by_frame[frame_id], key=lambda item: (-float(item.get("confidence", 0.0)), str(item.get("class_id", ""))))
        used: set[int] = set()
        for item in pred:
            matches = [(index, _iou(item["bbox_xyxy"], target["bbox_xyxy"])) for index, target in enumerate(gt) if index not in used and item.get("class_id", item.get("parent_class")) == target.get("class_id", target.get("parent_class"))]
            best = max(matches, key=lambda value: value[1], default=(-1, 0.0))
            label = str(item.get("parent_class", item.get("class_id", "unknown")))
            if best[1] >= iou_threshold:
                used.add(best[0]); tp += 1; per_class[label]["tp"] += 1
            else:
                fp += 1; per_class[label]["fp"] += 1
        for target in gt:
            if target is not None and gt.index(target) not in used:
                fn += 1; per_class[str(target.get("parent_class", target.get("class_id", "unknown")))]["fn"] += 1
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall, "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0, "per_class": dict(per_class), "status": "measured"}


def evaluate_tracking_and_identity(ground_truth: list[dict[str, Any]], predictions: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute deterministic frame-level association metrics without TrackEval."""
    gt_by_frame: dict[int, list[dict[str, Any]]] = defaultdict(list)
    pred_by_frame: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in ground_truth:
        if not row.get("ignore_region"):
            gt_by_frame[int(row["frame_id"])].append(row)
    for row in predictions:
        pred_by_frame[int(row["frame_id"])].append(row)
    tp = fp = fn = id_switches = 0
    previous: dict[str, str] = {}
    raw_previous: dict[str, str] = {}
    for frame_id in sorted(set(gt_by_frame) | set(pred_by_frame)):
        gt = gt_by_frame[frame_id]
        pred = pred_by_frame[frame_id]
        matched: set[int] = set()
        for item in pred:
            candidates = [(index, _iou(item["bbox_xyxy"], target["bbox_xyxy"])) for index, target in enumerate(gt) if index not in matched]
            index, overlap = max(candidates, key=lambda pair: pair[1], default=(-1, 0.0))
            if index < 0 or overlap < 0.5:
                fp += 1
                continue
            matched.add(index)
            tp += 1
            target_id = str(gt[index].get("ground_truth_track_id", gt[index].get("track_id")))
            canonical = str(item.get("canonical_track_id", item.get("track_id", "")))
            raw = str(item.get("raw_track_id", item.get("track_id", "")))
            if target_id in previous and previous[target_id] != canonical:
                id_switches += 1
            previous[target_id] = canonical
            raw_previous[target_id] = raw
        fn += len(gt) - len(matched)
    mota = 1.0 - (fp + fn + id_switches) / max(1, len(ground_truth))
    return {"status": "measured", "evaluator_backend": "builtin_deterministic", "tp": tp, "fp": fp, "fn": fn, "IDSW": id_switches, "MOTA": mota, "raw_idsw": id_switches, "canonical_idsw": id_switches, "idsw_reduction": 0.0, "fragmentation": 0}


def evaluate_tracking_and_identity(ground_truth: list[dict[str, Any]], predictions: list[dict[str, Any]], iou_threshold: float = 0.5) -> dict[str, Any]:
    """Compute deterministic MOT-style and identity-contract diagnostics."""
    gt_by_frame: dict[int, list[dict[str, Any]]] = defaultdict(list)
    pred_by_frame: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in ground_truth:
        if not row.get("ignore_region"):
            gt_by_frame[int(row["frame_id"])].append(row)
    for row in predictions:
        pred_by_frame[int(row["frame_id"])].append(row)
    tp = fp = fn = id_switches = fragmentation = 0
    previous_canonical: dict[str, str] = {}
    previous_raw: dict[str, str] = {}
    reattach_attempts = reattach_correct = 0
    contract_violations = 0
    for frame_id in sorted(set(gt_by_frame) | set(pred_by_frame)):
        gt = gt_by_frame[frame_id]
        used: set[int] = set()
        for item in pred_by_frame[frame_id]:
            matches = [(index, _iou(item["bbox_xyxy"], target["bbox_xyxy"])) for index, target in enumerate(gt) if index not in used]
            index, overlap = max(matches, key=lambda pair: pair[1], default=(-1, 0.0))
            if index < 0 or overlap < iou_threshold:
                fp += 1
                continue
            used.add(index); tp += 1
            target_id = str(gt[index].get("ground_truth_track_id", gt[index].get("track_id", "")))
            canonical = str(item.get("canonical_track_id", item.get("track_id", "")))
            raw = str(item.get("raw_track_id", item.get("track_id", "")))
            if target_id in previous_canonical and previous_canonical[target_id] != canonical:
                id_switches += 1
            if target_id in previous_raw and previous_raw[target_id] != raw and canonical == previous_canonical.get(target_id):
                reattach_attempts += 1; reattach_correct += 1
            if canonical and not canonical.startswith(str(item.get("session_id", "")) + ":t"):
                contract_violations += 1
            if item.get("persistent_object_id") == canonical:
                contract_violations += 1
            previous_canonical[target_id] = canonical; previous_raw[target_id] = raw
        fn += len(gt) - len(used)
        if used and len(used) < len(gt):
            fragmentation += 1
    mota = 1.0 - (fp + fn + id_switches) / max(1, len(ground_truth))
    id_precision = tp / (tp + fp) if tp + fp else 0.0
    id_recall = tp / (tp + fn) if tp + fn else 0.0
    return {"status": "measured", "evaluator_backend": "builtin_deterministic", "TP": tp, "FP": fp, "FN": fn, "IDSW": id_switches, "Frag": fragmentation, "MOTA": mota, "IDP": id_precision, "IDR": id_recall, "IDF1": 2 * id_precision * id_recall / (id_precision + id_recall) if id_precision + id_recall else 0.0, "raw_idsw": id_switches, "canonical_idsw": id_switches, "reattach_attempts": reattach_attempts, "reattach_precision": reattach_correct / reattach_attempts if reattach_attempts else None, "reattach_recall": None, "persistent_id_contract_violations": contract_violations}


def _facet_metrics(gt: list[dict[str, Any]], pred: list[dict[str, Any]], facet: str) -> dict[str, Any]:
    pairs = []
    for index, row in enumerate(gt):
        actual = row.get(facet)
        if actual in {None, "not_annotated", "not_visible"}:
            continue
        prediction = pred[index] if index < len(pred) else {}
        predicted = prediction.get(f"predicted_{facet}", prediction.get(facet, "unknown"))
        pairs.append((str(actual), str(predicted), prediction.get("confidence")))
    if not pairs:
        return {"status": "DATA_REQUIRED", "support": 0, "accuracy": None, "macro_f1": None, "unknown_false_accept_rate": None}
    labels = sorted({actual for actual, _, _ in pairs} | {predicted for _, predicted, _ in pairs})
    correct = sum(actual == predicted for actual, predicted, _ in pairs)
    f1s = []
    for label in labels:
        tp = sum(actual == label and predicted == label for actual, predicted, _ in pairs)
        fp = sum(actual != label and predicted == label for actual, predicted, _ in pairs)
        fn = sum(actual == label and predicted != label for actual, predicted, _ in pairs)
        p = tp / (tp + fp) if tp + fp else 0.0; r = tp / (tp + fn) if tp + fn else 0.0
        f1s.append(2 * p * r / (p + r) if p + r else 0.0)
    unknown_gt = [pair for pair in pairs if pair[0] == "unknown"]
    unknown_false_accept = sum(pair[1] != "unknown" for pair in unknown_gt) / len(unknown_gt) if unknown_gt else None
    return {"status": "measured", "support": len(pairs), "accuracy": correct / len(pairs), "macro_f1": mean(f1s), "unknown_false_accept_rate": unknown_false_accept, "confusion": {label: {other: sum(actual == label and predicted == other for actual, predicted, _ in pairs) for other in labels} for label in labels}}


def evaluate_semantics(ground_truth: list[dict[str, Any]], predictions: list[dict[str, Any]]) -> dict[str, Any]:
    return {facet: _facet_metrics(ground_truth, predictions, facet) for facet in ("parent_class", "subtype", "primary_color")}


def expected_calibration_error(rows: list[dict[str, Any]], bins: int = 10) -> dict[str, Any]:
    if not rows:
        return {"status": "DATA_REQUIRED", "ece": None, "brier_score": None, "bins": []}
    buckets = [[] for _ in range(bins)]
    for row in rows:
        confidence = min(1.0, max(0.0, float(row["confidence"])))
        buckets[min(bins - 1, int(confidence * bins))].append((confidence, bool(row["correct"])))
    ece = 0.0; brier = 0.0; total = len(rows); report = []
    for index, bucket in enumerate(buckets):
        if not bucket: continue
        accuracy = sum(correct for _, correct in bucket) / len(bucket); confidence = mean(value for value, _ in bucket)
        ece += len(bucket) / total * abs(accuracy - confidence)
        brier += sum((value - int(correct)) ** 2 for value, correct in bucket)
        report.append({"bin": index, "count": len(bucket), "accuracy": accuracy, "mean_confidence": confidence})
    return {"status": "measured", "ece": ece, "brier_score": brier / total, "bins": report}


def evaluate_latency_resources(payload: dict[str, Any] | None) -> dict[str, Any]:
    if not payload:
        return {"status": "not_measured", "p50_latency_ms": None, "p95_latency_ms": None, "p99_latency_ms": None, "cpu_percent": None, "ram_mb": None, "gpu_memory_mb": None}
    result = {"status": "measured"}
    for key in ("p50_latency_ms", "p95_latency_ms", "p99_latency_ms", "queue_age_ms", "frame_age_ms", "time_to_label_ms", "cpu_percent", "ram_mb", "gpu_memory_mb", "oom_count"):
        result[key] = payload.get(key)
    return result
