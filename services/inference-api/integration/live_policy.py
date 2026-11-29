"""One realtime policy for camera, network stream and clocked demo files."""
import os

# Default to native FP16 2B for 1.4s batch latency (~2-3s end-to-end label time)
# on both 8GB PC GPUs and 32GB Jetson AGX Orin without bitsandbytes dequantization
# overhead. Environment variables allow overriding to 4B or 8bit when desired.
MODEL_ID = os.environ.get("VLM_MODEL_ID", "Qwen/Qwen3-VL-2B-Instruct")
QUANTIZATION = os.environ.get("VLM_QUANTIZATION", "none")
TORCH_DTYPE = os.environ.get("VLM_TORCH_DTYPE", "float16")
CONSTRAIN_LABEL_FORMAT = True
PANEL_WIDTH = 512
PANEL_HEIGHT = 256
IMAGE_MAX_PIXELS = PANEL_WIDTH * PANEL_HEIGHT
MAX_NEW_TOKENS = 48
CPU_THREADS = 2
# Fast evidence scheduling so visible objects enter Qwen within ~0.15-0.25s.
MINIMUM_TRACK_AGE_FRAMES = 4
EVIDENCE_INTERVAL_FRAMES = 4
EVIDENCE_COLLECTION_DELAY_SECONDS = 0.15
EVENTS_PER_FRAME = 1
EVENT_INTERVAL_FRAMES = 60
# Batch 4 with cached regex DFA and SDPA gives maximum throughput and low latency.
TENSOR_BATCH_SIZE = 4
QUEUE_CAPACITY = 8
