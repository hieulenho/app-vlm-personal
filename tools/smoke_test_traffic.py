import json
import sys
import time
from pathlib import Path

import cv2
import requests

video_path = Path(sys.argv[1])
base_url = sys.argv[2].rstrip("/")
if not video_path.is_file():
    raise SystemExit(f"video not found: {video_path}")

health = requests.get(f"{base_url}/api/v1/health", timeout=15)
health.raise_for_status()
reset = requests.post(f"{base_url}/api/v1/vlm/reset", timeout=15)
reset.raise_for_status()

cap = cv2.VideoCapture(str(video_path))
if not cap.isOpened():
    raise SystemExit(f"could not open video: {video_path}")
source_fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
source_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
results = []
started = time.perf_counter()
for index in range(30):
    ok, frame = cap.read()
    if not ok:
        break
    ok, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
    if not ok:
        raise SystemExit(f"jpeg encode failed at frame {index}")
    response = requests.post(
        f"{base_url}/api/v1/detect",
        files={"file": (f"frame-{index}.jpg", encoded.tobytes(), "image/jpeg")},
        data={
            "model": "vlm_qwen2b",
            "use_gpu": "true",
            "reset_tracker": "true" if index == 0 else "false",
        },
        timeout=120,
    )
    response.raise_for_status()
    payload = response.json()
    detections = payload.get("detections", [])
    results.append({
        "frame": index + 1,
        "count": len(detections),
        "ids": [int(row["track_id"]) for row in detections if "track_id" in row],
        "accepted": sum(row.get("semantic_status") == "accepted" for row in detections),
        "pending": sum(row.get("semantic_status") == "pending" for row in detections),
        "errors": sum(row.get("semantic_status") == "error" for row in detections),
        "worker": payload.get("worker", {}).get("status"),
    })
cap.release()
elapsed = time.perf_counter() - started
summary = {
    "video": str(video_path),
    "source_fps": source_fps,
    "source_frames": source_frames,
    "frames_processed": len(results),
    "elapsed_seconds": round(elapsed, 3),
    "processing_fps": round(len(results) / elapsed, 3) if elapsed else 0.0,
    "unique_ids": sorted({track_id for row in results for track_id in row["ids"]}),
    "accepted_total": sum(row["accepted"] for row in results),
    "pending_total": sum(row["pending"] for row in results),
    "errors_total": sum(row["errors"] for row in results),
    "frames": results,
}
print(json.dumps(summary, ensure_ascii=False))
