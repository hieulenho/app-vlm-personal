import json
import sys
import time
from collections import Counter
from pathlib import Path

import cv2
import requests

video_path = Path(sys.argv[1])
base_url = sys.argv[2].rstrip("/")
out_path = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(".local-run/full-video-test.json")
request_timeout = 120

cap = cv2.VideoCapture(str(video_path))
if not cap.isOpened():
    raise SystemExit(f"could not open video: {video_path}")
source_fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
source_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
source_duration = source_frames / source_fps if source_fps else 0.0

requests_total = 0
http_errors = []
timeouts = 0
processed = 0
started = time.perf_counter()
all_ids = set()
id_first_frame = {}
id_last_frame = {}
id_presence = Counter()
accepted_by_id = Counter()
pending_by_id = Counter()
status_counts = Counter()
max_visible = 0

reset = requests.post(f"{base_url}/api/v1/vlm/reset", timeout=30)
reset.raise_for_status()

while True:
    ok, frame = cap.read()
    if not ok:
        break
    ok, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 82])
    if not ok:
        http_errors.append({"frame": processed + 1, "error": "jpeg_encode"})
        processed += 1
        continue
    frame_number = processed + 1
    try:
        response = requests.post(
            f"{base_url}/api/v1/detect",
            files={"file": (f"frame-{frame_number}.jpg", encoded.tobytes(), "image/jpeg")},
            data={
                "model": "vlm_qwen2b",
                "use_gpu": "true",
                "reset_tracker": "true" if frame_number == 1 else "false",
            },
            timeout=request_timeout,
        )
        requests_total += 1
        if response.status_code != 200:
            http_errors.append({"frame": frame_number, "status": response.status_code, "body": response.text[:500]})
        else:
            payload = response.json()
            detections = payload.get("detections", [])
            max_visible = max(max_visible, len(detections))
            for item in detections:
                track_id = int(item["track_id"])
                all_ids.add(track_id)
                id_first_frame.setdefault(track_id, frame_number)
                id_last_frame[track_id] = frame_number
                id_presence[track_id] += 1
                status = str(item.get("semantic_status", "missing"))
                status_counts[status] += 1
                if status == "accepted":
                    accepted_by_id[track_id] += 1
                elif status == "pending":
                    pending_by_id[track_id] += 1
    except requests.Timeout as exc:
        timeouts += 1
        http_errors.append({"frame": frame_number, "error": f"timeout: {exc}"})
    except Exception as exc:
        http_errors.append({"frame": frame_number, "error": str(exc)[:500]})
    processed += 1
    if processed % 100 == 0:
        elapsed = time.perf_counter() - started
        print(json.dumps({"progress_frames": processed, "source_frames": source_frames, "fps": round(processed / elapsed, 3), "ids": len(all_ids), "errors": len(http_errors)}), flush=True)

cap.release()
elapsed = time.perf_counter() - started
result = {
    "video": str(video_path),
    "source_fps": source_fps,
    "source_frames": source_frames,
    "source_duration_seconds": source_duration,
    "frames_processed": processed,
    "requests_total": requests_total,
    "elapsed_seconds": round(elapsed, 3),
    "processing_fps": round(processed / elapsed, 3) if elapsed else 0.0,
    "unique_track_ids": sorted(all_ids),
    "unique_track_count": len(all_ids),
    "max_visible_tracks": max_visible,
    "status_counts": dict(status_counts),
    "accepted_by_id": dict(accepted_by_id),
    "pending_by_id": dict(pending_by_id),
    "id_first_frame": id_first_frame,
    "id_last_frame": id_last_frame,
    "id_presence_frames": dict(id_presence),
    "timeouts": timeouts,
    "error_count": len(http_errors),
    "errors": http_errors[:100],
}
out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"complete": True, **{key: result[key] for key in ("frames_processed", "processing_fps", "unique_track_count", "max_visible_tracks", "status_counts", "timeouts", "error_count")}}, ensure_ascii=False))
