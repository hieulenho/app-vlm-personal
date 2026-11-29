# syntax=docker/dockerfile:1
FROM python:3.12-slim-bookworm

ARG TORCH_INDEX_URL=https://download.pytorch.org/whl/cu128
ARG TORCH_VERSION=2.11.0
ARG TORCHVISION_VERSION=0.26.0

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FOOTBALL_TRACKING_ROOT=/opt/tracking \
    TRACKING_ROOT=/opt/tracking \
    MODELS_ROOT=/models \
    YOLO_MODELS_DIR=/models/yolo \
    VLM_MODEL_CACHE=/models/hub \
    HF_HUB_CACHE=/models/hub \
    VLM_MODEL_ID=Qwen/Qwen3-VL-2B-Instruct \
    VLM_QUANTIZATION=none \
    VLM_TORCH_DTYPE=float16 \
    NVIDIA_VISIBLE_DEVICES=all \
    NVIDIA_DRIVER_CAPABILITIES=all \
    YOLO_CONFIG_DIR=/app/.runtime \
    IMAGEIO_FFMPEG_EXE=/usr/bin/ffmpeg

RUN apt-get update && apt-get install -y --no-install-recommends \
      ffmpeg libgl1 libglib2.0-0 libgomp1 libv4l-0 v4l-utils tini curl \
    && rm -rf /var/lib/apt/lists/*

# Install Tracking core & Qwen-VL / YOLOv8 / FastAPI runtime dependencies (NO embedded model weights)
COPY packages/tracking/ /opt/tracking/
RUN python -m pip install --no-cache-dir \
      torch==${TORCH_VERSION} torchvision==${TORCHVISION_VERSION} --index-url "${TORCH_INDEX_URL}" \
    && python -m pip install --no-cache-dir \
       -c /opt/tracking/requirements/constraints-py312.txt \
       -e "/opt/tracking[semantic]" \
       fastapi>=0.104.0 "uvicorn[standard]>=0.24.0" python-multipart>=0.0.6 \
       pydantic>=2.0.0 pydantic-settings>=2.0.0 \
       imageio-ffmpeg==0.6.0 lm-format-enforcer==0.11.3

WORKDIR /app
COPY requirements.txt ./
COPY app/ /app/app/
COPY integration/ /app/integration/
COPY model_init.py /app/model_init.py
COPY services/ /app/services/

RUN mkdir -p /app/data/vlm_sessions /app/data/detections /app/.runtime /models/yolo /models/hub

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s \
    CMD curl -fsS http://127.0.0.1:8000/api/v1/health || exit 1

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
