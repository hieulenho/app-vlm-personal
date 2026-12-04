# Local Model Cache Setup

The local profile stores YOLO/ReID checkpoints in the named `vlm-local-yolo` volume and
Qwen snapshots in `vlm-local-hub`. The core initializer uses the selected task profile
to resolve detector and ReID checkpoints and does not download Qwen. The optional `qwen`
profile initializes only `REQUIRED_VLM_MODELS` (2B by default).

Set these in `.env.local` when changing the profile:

```env
VLM_PROFILE=traffic_local_windows.yaml
REQUIRED_YOLO_MODELS=auto
REQUIRED_VLM_MODELS=Qwen/Qwen3-VL-2B-Instruct
VLM_MODEL_CACHE=./models/hub
YOLO_MODELS_DIR=./models/yolo
```

Model downloads can be large and require network access, disk, and permissions. A cache
marker/checkpoint failure stops the initializer with an actionable error. The demo never
commits checkpoint files, Hugging Face cache, or generated runtime data.
