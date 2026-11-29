"""
Model Volume Initializer for decoupled Docker Compose deployment.
Ensures /models/yolo and /models/hub contain the required YOLO26/YOLOv8 checkpoints
and Qwen3-VL HuggingFace weights without embedding multi-GB weights inside the app container.
Whenever you want to update or replace models later, simply drop files into ./models/yolo
or set VLM_MODEL_ID / VLM_MODEL_ID_4B in the deployment environment.
"""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import urllib.request


YOLO_DOWNLOAD_URLS = {
    "yolo26n.pt": "https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo26n.pt",
    "yolo26s.pt": "https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo26s.pt",
    "yolo26n-cls.pt": "https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo26n-cls.pt",
    "yolov8m.pt": "https://github.com/ultralytics/assets/releases/download/v8.2.0/yolov8m.pt",
    "yolov8n.pt": "https://github.com/ultralytics/assets/releases/download/v8.2.0/yolov8n.pt",
}


def ensure_yolo_weights(yolo_dir: Path, tracking_dir: Path) -> None:
    yolo_dir.mkdir(parents=True, exist_ok=True)
    required = [
        w.strip()
        for w in os.environ.get("REQUIRED_YOLO_MODELS", "yolo26n.pt,yolov8m.pt").split(",")
        if w.strip()
    ]
    for name in required:
        target = yolo_dir / name
        if target.is_file() and target.stat().st_size > 1024 * 100:
            print(f"[model-init] YOLO checkpoint ready: {target}", flush=True)
        else:
            url = YOLO_DOWNLOAD_URLS.get(name)
            if url:
                print(f"[model-init] Downloading {name} -> {target} ...", flush=True)
                tmp = target.with_suffix(".part")
                urllib.request.urlretrieve(url, tmp)
                tmp.replace(target)
                print(f"[model-init] Downloaded {name} ({target.stat().st_size // (1024*1024)} MB)", flush=True)
            else:
                from ultralytics import YOLO
                print(f"[model-init] Resolving {name} via Ultralytics ...", flush=True)
                old_cwd = Path.cwd()
                try:
                    os.chdir(yolo_dir)
                    YOLO(name)
                finally:
                    os.chdir(old_cwd)

        # Symlink into /opt/tracking if writable so Tracking resolves relative names seamlessly
        link_path = tracking_dir / name
        if tracking_dir.is_dir() and not link_path.exists():
            try:
                os.symlink(str(target), str(link_path))
            except OSError:
                pass


def _hf_snapshot_ready(hub_dir: Path, model_id: str) -> bool:
    repo_dir = hub_dir / f"models--{model_id.replace('/', '--')}" / "snapshots"
    if not repo_dir.is_dir():
        return False
    for snap in repo_dir.iterdir():
        if snap.is_dir() and (snap / "config.json").is_file() and any(snap.glob("*.safetensors")):
            return True
    return False


def ensure_qwen_weights(hub_dir: Path) -> None:
    skip_vlm = os.environ.get("SKIP_VLM_DOWNLOAD", "0").strip().lower() in {"1", "true", "yes"}
    if skip_vlm:
        print("[model-init] SKIP_VLM_DOWNLOAD=1 -> skipping Qwen download check.", flush=True)
        return

    configured = os.environ.get("REQUIRED_VLM_MODELS", "").strip()
    if configured:
        model_ids = list(dict.fromkeys(value.strip() for value in configured.split(",") if value.strip()))
    else:
        from services.inference_config import configured_model_ids

        model_ids = configured_model_ids()
    hub_dir.mkdir(parents=True, exist_ok=True)
    os.environ["HF_HUB_DISABLE_XET"] = "1"
    from huggingface_hub import snapshot_download

    for model_id in model_ids:
        if _hf_snapshot_ready(hub_dir, model_id):
            print(f"[model-init] VLM checkpoint already cached in volume: {model_id}", flush=True)
            continue

        print(f"[model-init] Downloading VLM checkpoint '{model_id}' into {hub_dir} ...", flush=True)
        snapshot_download(
            repo_id=model_id,
            cache_dir=str(hub_dir),
            allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model", "*.tiktoken", "*.jinja"],
            max_workers=3,
        )
        print(f"[model-init] VLM checkpoint ready: {model_id}", flush=True)


def main() -> None:
    models_root = Path(os.environ.get("MODELS_ROOT", "/models"))
    yolo_dir = Path(os.environ.get("YOLO_MODELS_DIR", str(models_root / "yolo")))
    hub_dir = Path(os.environ.get("VLM_MODEL_CACHE", str(models_root / "hub")))
    tracking_dir = Path(os.environ.get("FOOTBALL_TRACKING_ROOT", "/opt/tracking"))

    ensure_yolo_weights(yolo_dir, tracking_dir)
    ensure_qwen_weights(hub_dir)
    print("[model-init] All configured models are ready!", flush=True)


if __name__ == "__main__":
    main()
