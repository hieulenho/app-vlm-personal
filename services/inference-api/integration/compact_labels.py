"""Compact model answers with exact task labels, evidence identity and scores."""
from contextlib import contextmanager
import json
import math
import re


def _label_prompt(task, detector_hint=None):
    instruction = str(task.get("instruction") or "").strip()
    hint = f"Detector hint: {detector_hint}. " if detector_hint else ""
    prompt = (
        'Classify the central tracked object in this image, ignoring its neighbours. '
                            'The panels show repeated views of ONE object. '
                            + hint +
                            'If the object is a person/human without a vehicle, base must be pedestrian and subtype must be a pedestrian subtype or unknown. '
                            'Output exactly ONE flat JSON array with FIVE entries: '
                            '[base,subtype,color,base_confidence,subtype_confidence]. '
                            'The first three are strings. The last two are numbers from 0 to 1. '
                            'No outer array, no explanation. '
                            'Base choices: ' + json.dumps(task.get('allowed_labels', [])) + '. '
                            'Subtype choices by base: ' + json.dumps(task.get('fine_label_taxonomy', {})) + '. '
                            'Use unknown for unsupported fields. Judge subtype only from visible body geometry; '
                            'front-only or tiny views must have unknown subtype. A pickup has an integral short cargo tub; '
                            'a commercial truck with separate open deck is flatbed. '
                            'Color is the painted VEHICLE BODY, not rider clothing or cargo. '
                            'Return ONE flat five-entry array now.'
    )
    return prompt + (" " + instruction if instruction else "")


@contextmanager
def compact_jobs(queue_module):
    original = queue_module._qwen_job
    def job(event):
        result = original(event)
        task = event.get("semantic_task") or {}
        colors = sorted(getattr(queue_module, "_VISIBLE_COLOR_LABELS", (
            "black", "white", "gray", "silver", "red", "blue", "green", "yellow", "orange",
            "brown", "beige", "maroon", "purple", "pink", "gold")))
        result.update(track_id=int(event["track_id"]), evidence_frames=event.get("evidence_frame_indices") or [event["frame_index"]])
        result["label_choices"] = {
            "bases": list(dict.fromkeys([*task.get("allowed_labels", []), "unknown"])),
            "subtypes": list(dict.fromkeys([label for labels in task.get("fine_label_taxonomy", {}).values()
                                            for label in labels] + ["unknown"])),
            "colors": list(dict.fromkeys([*colors, "unknown"])),
        }
        result["prompt"] = _label_prompt(task, event.get("detector_class_name"))
        if (event.get("crop_quality") or {}).get("fine_eligible") is False:
            result["prompt"] += (
                " The source crop is too small to establish a subtype; upscaling does not add detail. "
                "Set subtype to unknown. Still assess base class and visible body color independently."
            )
        return result
    queue_module._qwen_job = job
    try:
        yield
    finally:
        queue_module._qwen_job = original


def expand_answers(result, jobs):
    batches = []
    for batch, job in zip(result["batches"], jobs, strict=True):
        answer = batch["answer"].strip()
        start = answer.find("[")
        if start < 0:
            raise ValueError("Qwen did not return its requested compact label array.")
        encoded = answer[start:]
        try:
            values, _ = json.JSONDecoder().raw_decode(encoded)
        except json.JSONDecodeError:
            # Repair only a flat compact array, never evaluate model text. Bare
            # labels must exactly match this job's choices (or explicit unknown).
            match = re.match(r"\[([^\[\]{}]*)\]", encoded)
            if not match:
                raise ValueError("Invalid Qwen compact array.") from None
            tokens = match.group(1).split(",")
            if len(tokens) not in (4, 5):
                raise ValueError("Invalid Qwen compact array length.")
            label_count = len(tokens) - 2
            choices = job.get("label_choices") or {}
            keys = ("bases", "subtypes", "colors")
            values = []
            for index, token in enumerate(tokens):
                token = token.strip()
                try:
                    value = json.loads(token)
                except json.JSONDecodeError:
                    allowed = choices.get(keys[index], []) if index < label_count else []
                    if index >= label_count or not (token in allowed or token.casefold() == "unknown"):
                        raise ValueError("Invalid bare Qwen label or confidence.") from None
                    value = "unknown" if token.casefold() == "unknown" else token
                values.append(value)
        if isinstance(values, list) and len(values) == 1 and isinstance(values[0], list):
            values = values[0]
        if isinstance(values, list) and len(values) == 1 and isinstance(values[0], dict):
            row = values[0]
            values = [row["base"], row["subtype"]]
            if "color" in row:
                values.append(row["color"])
            values.extend([row["base_confidence"], row["subtype_confidence"]])
        # A missing color does not justify inventing one or killing the stream.
        no_color = isinstance(values, list) and len(values) == 4
        label_count = 2 if no_color else 3
        if (not isinstance(values, list) or len(values) not in (4, 5)
                or not all(isinstance(value, str) for value in values[:label_count])
                or any(isinstance(value, bool) or not isinstance(value, (int, float))
                       or not math.isfinite(value) or not 0 <= value <= 1 for value in values[label_count:label_count + 2])):
            raise ValueError("Invalid Qwen label array; no labels were synthesized.")
        base, fine = values[:2]
        confidence, fine_confidence = values[label_count:label_count + 2]
        attributes = {} if no_color else {"color": values[2]}
        row = {"track_id": job["track_id"], "class_label": base, "fine_label": fine,
               "fine_label_type": "subtype", "attributes": attributes,
               "confidence": confidence, "fine_confidence": fine_confidence,
               "evidence_frames": job["evidence_frames"]}
        batches.append({**batch, "raw_compact_answer": batch["answer"],
                        "answer": json.dumps({"track_predictions": [row]}, separators=(",", ":"))})
    return {**result, "batches": batches}
