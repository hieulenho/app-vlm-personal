"""Paired comparison of detailed traffic VLM labels on reviewed ground truth.

This module intentionally evaluates recorded prediction artifacts.  It never runs a
model and never treats model proposals or unverifiable annotations as ground truth.
"""

from __future__ import annotations

import csv
import json
import math
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from football_tracking.detection.serialization import file_sha256


class TrafficLabelComparisonError(RuntimeError):
    """Raised for malformed comparison manifests or artifacts."""


_LABEL_KEYS = {
    "parent": ("class_label", "label", "base_label"),
    "fine": ("fine_label", "subtype", "detailed_label"),
    "color": ("color_label", "visible_color", "color"),
}


def build_traffic_label_comparison(
    manifest_path: str | Path,
    output_dir: str | Path,
    *,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Build a paired report from one reviewed GT and one artifact per model.

    A missing artifact or incomplete review produces a ``DATA_REQUIRED`` report,
    rather than a result with invented zeros.  The report remains useful as a
    reproducible checklist and is never marked as a real measurement in that state.
    """
    manifest_file = Path(manifest_path).resolve()
    if not manifest_file.is_file():
        raise TrafficLabelComparisonError(f"Manifest does not exist: {manifest_file}")
    raw = yaml.safe_load(manifest_file.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise TrafficLabelComparisonError("Manifest root must be a mapping.")
    samples = raw.get("samples")
    models = raw.get("models")
    if not isinstance(samples, list) or not samples:
        raise TrafficLabelComparisonError("Manifest requires a non-empty samples list.")
    if not isinstance(models, list) or len(models) < 2:
        raise TrafficLabelComparisonError("Manifest requires at least two paired models.")

    missing: list[str] = []
    sample_rows: list[dict[str, Any]] = []
    model_rows: dict[str, list[dict[str, Any]]] = {}
    artifact_records: list[dict[str, Any]] = []
    model_names: list[str] = []
    for model_index, model in enumerate(models):
        if not isinstance(model, dict):
            raise TrafficLabelComparisonError(f"models[{model_index}] must be a mapping.")
        model_name = str(model.get("id") or model.get("model_id") or "").strip()
        if not model_name or model_name in model_names:
            raise TrafficLabelComparisonError(f"models[{model_index}] has missing or duplicate id.")
        model_names.append(model_name)
        model_rows[model_name] = []

    for sample_index, sample in enumerate(samples):
        if not isinstance(sample, dict):
            raise TrafficLabelComparisonError(f"samples[{sample_index}] must be a mapping.")
        sample_id = str(sample.get("sample_id") or "").strip()
        if not sample_id:
            raise TrafficLabelComparisonError(f"samples[{sample_index}] requires sample_id.")
        gt = sample.get("ground_truth")
        gt_issue = _ground_truth_issue(gt)
        gt_tracks = _tracks(gt) if isinstance(gt, dict) else {}
        if gt_issue:
            missing.append(f"{sample_id}: {gt_issue}")
        if not gt_tracks:
            missing.append(f"{sample_id}: ground_truth.tracks is empty or missing")
        sample_predictions: dict[str, dict[str, Any]] = {}
        sample_latencies: dict[str, list[float]] = {}
        sample_artifacts: list[dict[str, Any]] = []
        # The reviewed GT declares the evidence bundle; predictions must match it.
        expected_digest = _evidence_digest(gt)
        if not expected_digest:
            missing.append(f"{sample_id}: evidence_sha256 is missing")
        for model in models:
            model_name = str(model.get("id") or model.get("model_id")).strip()
            prediction_value = model.get("prediction")
            if isinstance(prediction_value, dict):
                prediction = prediction_value
                prediction_path = None
            else:
                prediction_path = _resolve_optional(prediction_value, manifest_file.parent)
                if prediction_path is None or not prediction_path.is_file():
                    missing.append(f"{sample_id}/{model_name}: prediction artifact is missing")
                    prediction = {}
                else:
                    prediction = _read_json(prediction_path, f"{sample_id}/{model_name}")
                    record = {"sample_id": sample_id, "model": model_name, "artifact": "prediction", "path": str(prediction_path), "sha256": file_sha256(prediction_path)}
                    artifact_records.append(record)
                    sample_artifacts.append(record)
            prediction_digest = _evidence_digest(prediction)
            if not prediction_digest:
                missing.append(f"{sample_id}/{model_name}: prediction evidence_sha256 is missing")
            elif expected_digest and prediction_digest != expected_digest:
                missing.append(f"{sample_id}/{model_name}: evidence_sha256 does not match reviewed sample")
            sample_predictions[model_name] = prediction
            latencies = _latencies(prediction)
            latency_value = model.get("latency")
            if latency_value:
                latency_path = _resolve_optional(latency_value, manifest_file.parent)
                if latency_path is None or not latency_path.is_file():
                    missing.append(f"{sample_id}/{model_name}: latency artifact is missing")
                else:
                    latency_payload = _read_json(latency_path, f"{sample_id}/{model_name} latency")
                    latencies.extend(_latencies(latency_payload))
                    record = {"sample_id": sample_id, "model": model_name, "artifact": "latency", "path": str(latency_path), "sha256": file_sha256(latency_path)}
                    artifact_records.append(record)
                    sample_artifacts.append(record)
            sample_latencies[model_name] = latencies

        evaluated_models = _evaluate_sample(gt_tracks, sample_predictions, sample_latencies, model_names)
        for model_name in model_names:
            evaluated_models[model_name]["latency_values_ms"] = sample_latencies[model_name]
        sample_rows.append({
            "sample_id": sample_id,
            "frame_count": _positive_int(sample.get("frame_count")),
            "ground_truth_source": str(gt.get("source") or "") if isinstance(gt, dict) else "",
            "models": evaluated_models,
            "artifacts": sample_artifacts,
        })

    status = "DATA_REQUIRED" if missing else "ok"
    model_results = _aggregate_models(sample_rows, model_names, suppress_metrics=bool(missing))
    baseline = model_names[0]
    deltas = _deltas(model_results, baseline)
    output_root = Path(output_dir).resolve()
    paths = {
        "json": output_root / "traffic_label_comparison.json",
        "csv": output_root / "traffic_label_comparison.csv",
        "markdown": output_root / "traffic_label_comparison.md",
    }
    existing = [path for path in paths.values() if path.exists()]
    if existing and not overwrite:
        raise TrafficLabelComparisonError("Output exists and overwrite=false: " + ", ".join(map(str, existing)))
    payload: dict[str, Any] = {
        "schema_version": 1,
        "created_at": datetime.now(UTC).isoformat(),
        "status": status,
        "measurement_status": "REAL_REVIEWED_GT" if status == "ok" else "NOT_A_MEASUREMENT",
        "manifest": str(manifest_file),
        "manifest_sha256": file_sha256(manifest_file),
        "scope": str(raw.get("scope") or "paired detailed traffic labels"),
        "limitations": [
            "This report compares recorded artifacts; it does not run inference.",
            "Coverage is separate from accuracy and rejected/unknown labels count as errors.",
            "Latency statistics are reported only when timing artifacts contain finite milliseconds.",
            "No model measurement is inferred when an artifact or reviewed GT is absent.",
        ],
        "missing_data": missing,
        "model_order": model_names,
        "baseline_model": baseline,
        "models": model_results,
        "paired_deltas_vs_baseline": deltas,
        "per_sample": sample_rows,
        "artifacts": artifact_records,
    }
    output_root.mkdir(parents=True, exist_ok=True)
    _write_json(paths["json"], payload)
    _write_csv(paths["csv"], model_results)
    _write_text(paths["markdown"], _markdown(payload))
    return {"status": status, "measurement_status": payload["measurement_status"], "paths": {k: str(v) for k, v in paths.items()}, "models": model_results, "missing_data": missing}


def _ground_truth_issue(gt: Any) -> str | None:
    if not isinstance(gt, dict):
        return "ground_truth is missing"
    review = gt.get("review")
    if not isinstance(review, dict) or str(review.get("status", "")).lower() != "reviewed":
        return "ground_truth review status is not reviewed"
    required = ("annotator", "reviewed_at", "method", "source")
    if any(not str(review.get(key, "") or gt.get(key, "")).strip() for key in required):
        return "ground_truth review provenance is incomplete"
    source_kind = str(gt.get("source_kind") or review.get("source_kind") or "").lower()
    if source_kind not in {"human_reviewed", "official"}:
        return "ground_truth source_kind must be human_reviewed or official"
    return None


def _evidence_digest(value: Any) -> str | None:
    """Return the declared shared evidence digest, never a digest of predictions."""
    if not isinstance(value, dict):
        return None
    for key in ("evidence_sha256", "evidence_digest", "evidence_bundle_sha256"):
        digest = str(value.get(key) or "").strip().lower()
        if len(digest) == 64 and all(char in "0123456789abcdef" for char in digest):
            return digest
    evidence = value.get("evidence")
    if isinstance(evidence, dict):
        return _evidence_digest(evidence)
    return None


def _tracks(value: dict[str, Any]) -> dict[int, dict[str, Any]]:
    result = {}
    for row in value.get("tracks", []):
        if isinstance(row, dict) and row.get("track_id") is not None:
            result[int(row["track_id"])] = row
    return result


def _prediction_tracks(value: dict[str, Any]) -> dict[int, dict[str, Any]]:
    tracks = value.get("tracks")
    if not isinstance(tracks, list):
        # Accept a worker report that stores its completed rows under results.
        tracks = value.get("results", [])
    return _tracks({"tracks": tracks})


def _evaluate_sample(gt: dict[int, dict[str, Any]], predictions: dict[str, dict[str, Any]], latencies: dict[str, list[float]], model_names: list[str]) -> dict[str, dict[str, Any]]:
    output = {}
    for name in model_names:
        predicted = _prediction_tracks(predictions[name])
        dimensions = {}
        for dimension in ("parent", "fine", "color"):
            labeled_gt = [(track_id, row) for track_id, row in gt.items() if _label(row, dimension) != "unknown"]
            correct = accepted = 0
            for track_id, expected_row in labeled_gt:
                expected = _label(expected_row, dimension)
                actual = _label(predicted.get(track_id, {}), dimension)
                accepted += int(actual != "unknown")
                correct += int(actual == expected)
            total = len(labeled_gt)
            dimensions[dimension] = {"gt_count": total, "correct": correct, "accepted": accepted, "accuracy": _ratio(correct, total), "coverage": _ratio(accepted, total), "selective_accuracy": _ratio(correct, accepted)}
        output[name] = {"dimensions": dimensions, "latency_ms": _latency_summary(latencies[name])}
    return output


def _aggregate_models(samples: list[dict[str, Any]], names: list[str], *, suppress_metrics: bool = False) -> list[dict[str, Any]]:
    result = []
    for name in names:
        totals = {dimension: {"gt_count": 0, "correct": 0, "accepted": 0} for dimension in ("parent", "fine", "color")}
        latencies = []
        for sample in samples:
            row = sample["models"][name]
            for dimension, values in row["dimensions"].items():
                for key in totals[dimension]: totals[dimension][key] += int(values[key])
            latencies.extend(_finite_numbers(row.get("latency_values_ms", [])))
        dimensions = {}
        for dimension, values in totals.items():
            dimensions[dimension] = {**values, "accuracy": None if suppress_metrics else _ratio(values["correct"], values["gt_count"]), "coverage": None if suppress_metrics else _ratio(values["accepted"], values["gt_count"]), "selective_accuracy": None if suppress_metrics else _ratio(values["correct"], values["accepted"])}
        result.append({"model": name, "dimensions": dimensions, "latency_ms": {"p50": None if suppress_metrics else _percentile(latencies, 0.50), "p95": None if suppress_metrics else _percentile(latencies, 0.95), "sample_count": len(latencies)}})
    return result


def _deltas(models: list[dict[str, Any]], baseline: str) -> list[dict[str, Any]]:
    base = next(row for row in models if row["model"] == baseline)
    rows = []
    for row in models:
        if row["model"] == baseline: continue
        delta = {"model": row["model"], "vs": baseline, "latency_ms": {key: _subtract(row["latency_ms"].get(key), base["latency_ms"].get(key)) for key in ("p50", "p95")}, "dimensions": {dimension: {metric: _subtract(row["dimensions"][dimension].get(metric), base["dimensions"][dimension].get(metric)) for metric in ("accuracy", "coverage", "selective_accuracy")} for dimension in ("parent", "fine", "color")}}
        rows.append(delta)
    return rows


def _label(row: dict[str, Any], dimension: str) -> str:
    value = next((row.get(key) for key in _LABEL_KEYS[dimension] if row.get(key) is not None), None)
    if dimension == "color" and value is None: value = (row.get("attributes") or {}).get("color") if isinstance(row.get("attributes"), dict) else None
    value = str(value or "unknown").strip().casefold().replace("_", " ")
    return value or "unknown"


def _latencies(value: dict[str, Any]) -> list[float]:
    found: list[float] = []
    for key in ("latencies_ms", "inference_latencies_ms", "latency_ms", "inference_ms"):
        candidate = value.get(key)
        candidates = candidate if isinstance(candidate, list) else [candidate]
        found.extend(_finite_numbers(candidates))
    timing = value.get("timing")
    if isinstance(timing, dict): found.extend(_latencies(timing))
    return found


def _latency_summary(values: list[float]) -> dict[str, Any]:
    return {"p50": _percentile(values, .5), "p95": _percentile(values, .95), "sample_count": len(values)}


def _percentile(values: list[float], quantile: float) -> float | None:
    values = sorted(_finite_numbers(values))
    if not values: return None
    position = (len(values) - 1) * quantile
    lower, upper = math.floor(position), math.ceil(position)
    if lower == upper: return round(values[lower], 6)
    return round(values[lower] + (values[upper] - values[lower]) * (position - lower), 6)


def _finite_numbers(values: Any) -> list[float]:
    result = []
    for value in values if isinstance(values, list) else [values]:
        try:
            number = float(value)
            if math.isfinite(number) and number >= 0: result.append(number)
        except (TypeError, ValueError): pass
    return result


def _ratio(numerator: int, denominator: int) -> float | None: return round(numerator / denominator, 6) if denominator else None

def _subtract(left: Any, right: Any) -> float | None: return round(float(left) - float(right), 6) if left is not None and right is not None else None

def _positive_int(value: Any) -> int | None:
    try: return int(value) if int(value) > 0 else None
    except (TypeError, ValueError): return None


def _resolve_optional(value: Any, base: Path) -> Path | None:
    if not isinstance(value, (str, Path)) or not str(value).strip(): return None
    path = Path(value)
    return path.resolve() if path.is_absolute() else (base / path).resolve()


def _read_json(path: Path, label: str) -> dict[str, Any]:
    try: value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc: raise TrafficLabelComparisonError(f"Could not read {label}: {path}") from exc
    if not isinstance(value, dict): raise TrafficLabelComparisonError(f"Artifact must be a JSON object: {path}")
    return value


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp"); temporary.write_text(json.dumps(payload, indent=2), encoding="utf-8"); temporary.replace(path)


def _write_text(path: Path, text: str) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp"); temporary.write_text(text, encoding="utf-8"); temporary.replace(path)


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fields = ["model"] + [f"{dimension}_{metric}" for dimension in ("parent", "fine", "color") for metric in ("gt_count", "correct", "accepted", "accuracy", "coverage", "selective_accuracy")] + ["latency_p50_ms", "latency_p95_ms", "latency_sample_count"]
    with path.with_suffix(path.suffix + ".tmp").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields); writer.writeheader()
        for row in rows:
            flat = {"model": row["model"], "latency_p50_ms": row["latency_ms"].get("p50"), "latency_p95_ms": row["latency_ms"].get("p95"), "latency_sample_count": row["latency_ms"].get("sample_count")}
            for dimension, values in row["dimensions"].items():
                flat.update({f"{dimension}_{key}": value for key, value in values.items()})
            writer.writerow(flat)
    path.with_suffix(path.suffix + ".tmp").replace(path)


def _markdown(payload: dict[str, Any]) -> str:
    lines = ["# Paired detailed traffic VLM label comparison", "", f"Status: **{payload['status']}**. Measurement status: **{payload['measurement_status']}**.", "", "Unknown/rejected labels count as errors for accuracy and are counted separately in coverage. All models use the same reviewed GT tracks.", "", "| Model | Parent accuracy | Fine accuracy | Color accuracy | Parent coverage | Fine coverage | Color coverage | p50 latency (ms) | p95 latency (ms) |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in payload["models"]:
        d = row["dimensions"]
        lines.append(f"| {row['model']} | {_fmt_pct(d['parent']['accuracy'])} | {_fmt_pct(d['fine']['accuracy'])} | {_fmt_pct(d['color']['accuracy'])} | {_fmt_pct(d['parent']['coverage'])} | {_fmt_pct(d['fine']['coverage'])} | {_fmt_pct(d['color']['coverage'])} | {_fmt(row['latency_ms']['p50'])} | {_fmt(row['latency_ms']['p95'])} |")
    if payload["missing_data"]:
        lines.extend(["", "## Data required", *[f"- {item}" for item in payload["missing_data"]]])
    lines.extend(["", "## Provenance", f"- Manifest SHA-256: `{payload['manifest_sha256']}`", "- This tool does not run inference or promote model proposals to GT."])
    return "\n".join(lines) + "\n"


def _fmt(value: Any) -> str: return "n/a" if value is None else f"{float(value):.3f}"
def _fmt_pct(value: Any) -> str: return "n/a" if value is None else f"{100 * float(value):.2f}%"


__all__ = ["TrafficLabelComparisonError", "build_traffic_label_comparison"]
