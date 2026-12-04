from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Query
from fastapi.responses import JSONResponse, StreamingResponse, Response
from typing import Optional, List, Any
import cv2
import io
import os
import time
from starlette.concurrency import run_in_threadpool
from collections import OrderedDict

from ..models.object_detector import MilitaryObjectDetector
from ..models.vlm_tracker import VlmRealtimeEngine, DirectCaptureManager
from ..utils.image_utils import (
    read_image_from_bytes, encode_image_to_bytes, resize_image
)
from services.gateway import SplitVlmRealtimeEngine, SplitYoloDetector, annotate_frame
from ..utils.video_utils import VideoProcessor, test_camera_connection, extract_frames_from_video
from ..core.config import settings
from ..utils.source_validation import validate_capture_source, validate_stream_source

router = APIRouter()

# Detector cache to avoid reloading models
detector_cache: OrderedDict[str, Any] = OrderedDict()
direct_capture = DirectCaptureManager()
MAX_VLM_SESSIONS = int(os.environ.get("MAX_VLM_SESSIONS", "8"))

VLM_MODELS = {"vlm_qwen2b", "vlm_qwen4b", "vlm_yolo26", "vlm"}
YOLO_MODELS = {"yolov8n", "yolov8s", "yolov8m", "yolov8l", "yolov8x"}


def get_detector(model_name: str, use_gpu: bool = True, use_tensorrt: bool = False, *, source_scope: str = "video", client_session_id: str | None = None) -> Any:
    normalized = (model_name or "yolov8m").strip().lower()
    if normalized in VLM_MODELS or normalized.startswith("vlm"):
        variant = "vlm_qwen4b" if "4b" in normalized else ("vlm_yolo26_only" if "yolo26" in normalized else "vlm_qwen2b")
        cache_key = f"{source_scope}_vlm_{variant}_{use_gpu}_{client_session_id or 'default'}"
        if cache_key not in detector_cache:
            print(f"[API] Initializing Realtime VLM Engine: {variant} | GPU={use_gpu}")
            engine_type = SplitVlmRealtimeEngine if os.environ.get("VLM_SPLIT_SERVICES", "false").lower() in {"1", "true", "yes", "on"} else VlmRealtimeEngine
            detector_cache[cache_key] = engine_type(
                model_variant=variant,
                prefer_gpu=use_gpu,
                profile_name=os.environ.get("VLM_PROFILE", "traffic_realtime.yaml"),
            )
        detector_cache.move_to_end(cache_key)
        while len(detector_cache) > MAX_VLM_SESSIONS:
            _, evicted = detector_cache.popitem(last=False)
            close = getattr(evicted, "close", None)
            if callable(close):
                close()
        return detector_cache[cache_key]

    if normalized not in YOLO_MODELS:
        normalized = "yolov8m"

    cache_key = f"{normalized}_{use_gpu}_{use_tensorrt}"
    if cache_key not in detector_cache:
        if os.environ.get("VLM_SPLIT_SERVICES", "false").lower() in {"1", "true", "yes", "on"}:
            detector_cache[cache_key] = SplitYoloDetector(normalized, use_gpu, use_tensorrt)
        else:
            print(f"[API] Loading YOLO model into cache: {normalized}.pt | GPU={use_gpu} | TRT={use_tensorrt}")
            detector_cache[cache_key] = MilitaryObjectDetector(
                model_path=f"{normalized}.pt",
                confidence=settings.YOLO_CONFIDENCE,
                target_classes=settings.TARGET_CLASSES,
                prefer_gpu=use_gpu,
                use_tensorrt=use_tensorrt
            )
    return detector_cache[cache_key]


# Standard YOLO is loaded lazily; split VLM mode must not load a model in the gateway.
object_detector: Any | None = None


def get_default_object_detector() -> Any:
    global object_detector
    if object_detector is None:
        object_detector = get_detector("yolov8m", use_gpu=False)
    return object_detector


@router.post("/detect")
async def detect_objects(
    file: UploadFile = File(...),
    model: str = Form("yolov8m"),
    return_image: bool = Form(False),
    use_gpu: bool = Form(True),
    use_tensorrt: bool = Form(False),
    reset_tracker: bool = Form(False),
    client_session_id: str | None = Form(None),
    client_generation: int = Form(0),
):
    """
    Detect & track objects in uploaded frame using either VLM Realtime (F:\\Tracking:
    YOLO26 + TrackTrack + Qwen3-VL) or standard YOLOv8 (n/s/m/l/x).
    """
    try:
        image_bytes = await file.read(settings.MAX_IMAGE_SIZE_MB * 1024 * 1024 + 1)
        image = read_image_from_bytes(
            image_bytes,
            max_bytes=settings.MAX_IMAGE_SIZE_MB * 1024 * 1024,
            max_pixels=settings.MAX_IMAGE_PIXELS,
        )

        engine = get_detector(model, use_gpu, use_tensorrt, client_session_id=client_session_id)

        if isinstance(engine, (VlmRealtimeEngine, SplitVlmRealtimeEngine)):
            if reset_tracker:
                await run_in_threadpool(engine.reset)
            vlm_result = await run_in_threadpool(engine.process_frame, image)
            vlm_result["client_session_id"] = client_session_id
            vlm_result["client_generation"] = client_generation
            detections = vlm_result["detections"]
            if return_image:
                annotated = annotate_frame(image, detections)
                img_bytes = encode_image_to_bytes(annotated)
                return StreamingResponse(io.BytesIO(img_bytes), media_type="image/jpeg")

            return {
                "success": True,
                "mode": "vlm",
                "schema_version": vlm_result.get("schema_version", "vlm.split.v1"),
                "session_id": vlm_result.get("session_id"),
                "generation_id": vlm_result.get("generation_id", 0),
                "frame_id": vlm_result.get("frame_id", 0),
                "count": len(detections),
                "detections": detections,
                "all_tracks": vlm_result.get("all_tracks", detections),
                "worker": vlm_result.get("worker", {}),
                "timing": vlm_result.get("timing", {}),
                "identity_diagnostics": vlm_result.get("identity_diagnostics", {}),
            }

        # Standard YOLOv8 path
        detections = engine.detect_objects(image)
        if return_image:
            annotated_image = engine.draw_detections(image, detections)
            img_bytes = encode_image_to_bytes(annotated_image)
            return StreamingResponse(io.BytesIO(img_bytes), media_type="image/jpeg")

        return {
            "success": True,
            "mode": "yolo",
            "count": len(detections),
            "detections": detections,
            "all_tracks": detections,
        }

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/vlm/reset")
async def reset_vlm_tracker(model: str = Form("vlm_qwen2b"), use_gpu: bool = Form(True)):
    """Reset the stateful TrackTrack + VLM history when starting a new video/stream."""
    for key, inst in list(detector_cache.items()):
        if isinstance(inst, (VlmRealtimeEngine, SplitVlmRealtimeEngine)):
            inst.reset()
    return {"success": True, "message": "VLM tracker state reset"}


# ============================================================================
# Direct Hardware HDMI / USB Screen Capture Endpoints (No HTTP/RTSP required)
# ============================================================================

@router.get("/capture/devices")
async def list_capture_devices():
    """List direct HDMI/USB capture devices (/dev/video* on Jetson/Linux, DirectShow on Windows)."""
    return {
        "success": True,
        "devices": DirectCaptureManager.list_capture_devices(),
    }


@router.post("/capture/start")
async def start_direct_capture(
    device: str = Form("0"),
    model: str = Form("vlm_qwen2b"),
    use_gpu: bool = Form(True),
    width: int = Form(1280),
    height: int = Form(720),
    fps: int = Form(30),
):
    """
    Start direct capture from USB/HDMI Capture Card (receiving laptop screen via HDMI)
    or direct screen capture without going through HTTP/RTSP.
    """
    try:
        source = validate_capture_source(device)
        if not 1 <= width <= 7680 or not 1 <= height <= 4320 or not 1 <= fps <= 240:
            raise ValueError("capture dimensions or FPS are outside configured bounds")
        status = await run_in_threadpool(direct_capture.start,
            source=source,
            model_name=model,
            use_gpu=use_gpu,
            detector_getter=lambda name, gpu, trt: get_detector(name, gpu, trt, source_scope="capture"),
            width=width,
            height=height,
            fps=fps,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"success": True, **status}


@router.post("/capture/pause")
async def pause_direct_capture():
    return direct_capture.pause(True)

@router.post("/capture/resume")
async def resume_direct_capture():
    return direct_capture.pause(False)

@router.post("/capture/stop")
async def stop_direct_capture():
    """Stop active direct hardware capture session."""
    stopped = await run_in_threadpool(direct_capture.stop)
    return {"success": stopped, "status": "stopped" if stopped else "stopping"}


@router.get("/capture/frame.jpg")
async def get_direct_capture_jpeg():
    """Return the latest raw JPEG frame from the direct HDMI/USB capture device."""
    if not direct_capture.latest_jpeg:
        raise HTTPException(status_code=404, detail=direct_capture.error or "Waiting for capture frame...")
    return Response(
        content=direct_capture.latest_jpeg,
        media_type="image/jpeg",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
    )


@router.get("/capture/state")
async def get_direct_capture_state(include_frame: bool = Query(False)):
    """Optionally return an atomic image/detection snapshot for browser rendering."""
    return JSONResponse(direct_capture.snapshot(include_frame), headers={"Cache-Control": "no-store"})

@router.get("/capture/stream.mjpg")
async def stream_direct_capture_mjpeg():
    """Multipart MJPEG stream from direct hardware capture for low-latency viewing."""
    def generate():
        last_sent = None
        while direct_capture.running:
            jpg = direct_capture.latest_jpeg
            if jpg and jpg is not last_sent:
                last_sent = jpg
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n"
                    b"Content-Length: " + str(len(jpg)).encode("ascii") + b"\r\n\r\n" + jpg + b"\r\n"
                )
            time.sleep(0.03)

    return StreamingResponse(
        generate(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@router.post("/stream/test")
async def test_stream(url: str = Form(...)):
    """Test camera stream connection"""
    try:
        url = validate_stream_source(url)
        result = test_camera_connection(url, timeout=settings.STREAM_TIMEOUT)
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/stream/detect")
async def detect_from_stream(
    url: str = Form(...),
    num_frames: int = Form(10)
):
    """Detect objects from video stream"""
    try:
        url = validate_stream_source(url)
        if not 1 <= num_frames <= 300:
            raise ValueError("num_frames must be between 1 and 300")
        processor = VideoProcessor(url, skip_frames=5)
        all_results = []
        frame_count = 0
        for frame in processor.process_frames(max_frames=num_frames):
            detections = get_default_object_detector().detect_objects(frame)
            all_results.append({
                "frame": frame_count,
                "detections": detections
            })
            frame_count += 1
        return {
            "success": True,
            "frames_processed": frame_count,
            "results": all_results
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/video/detect")
async def detect_from_video(
    file: UploadFile = File(...),
    num_frames: int = Form(10)
):
    """Detect objects from uploaded video"""
    try:
        import tempfile
        import os

        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name

        try:
            frames = extract_frames_from_video(tmp_path, num_frames)
            all_results = []
            for idx, frame in enumerate(frames):
                detections = get_default_object_detector().detect_objects(frame)
                all_results.append({
                    "frame": idx,
                    "detections": detections
                })
            return {
                "success": True,
                "frames_processed": len(frames),
                "results": all_results
            }
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/video/detect_video_file")
async def detect_video_file_and_return(
    file: UploadFile = File(...),
    skip_frames: int = Form(2),
    model: str = Form("yolov8m"),
    use_gpu: bool = Form(False),
    use_tensorrt: bool = Form(False),
):
    """Process video, annotate it, and return the .mp4 file."""
    import tempfile
    import os
    from starlette.background import BackgroundTasks
    from fastapi.responses import FileResponse

    allowed_models = ["yolov8n", "yolov8s", "yolov8m", "yolov8l", "yolov8x"]
    if model not in allowed_models:
        model = "yolov8m"

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as tmp_in:
            content = await file.read()
            tmp_in.write(content)
            input_path = tmp_in.name

        output_fd, output_path = tempfile.mkstemp(suffix='.mp4')
        os.close(output_fd)

        detector = get_detector(model, use_gpu, use_tensorrt)

        from ..utils.video_utils import process_and_annotate_video
        process_and_annotate_video(
            input_path=input_path,
            output_path=output_path,
            detector=detector,
            skip_frames=skip_frames
        )

        def cleanup(paths):
            for p in paths:
                if os.path.exists(p):
                    try:
                        os.remove(p)
                    except Exception:
                        pass

        tasks = BackgroundTasks()
        tasks.add_task(cleanup, [input_path, output_path])

        return FileResponse(
            path=output_path,
            media_type="video/mp4",
            filename=f"annotated_{file.filename}",
            background=tasks
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """Fast liveness probe; it does not load models or call dependencies."""
    return {"schema_version": "observability_contract.v1", "status": "alive", "service": "vlm-inference-api", "split_mode": os.environ.get("VLM_SPLIT_SERVICES", "false").lower() in {"1", "true", "yes", "on"}, "models_supported": ["vlm_qwen2b", "vlm_qwen4b", "yolov8n", "yolov8s", "yolov8m", "yolov8l", "yolov8x"]}


@router.get("/ready")
async def readiness_check():
    """Bounded readiness: detector/tracker are core; semantic may be degraded."""
    dependencies = {"detector": "unknown", "tracker": "unknown", "semantic": "degraded"}
    if os.environ.get("VLM_SPLIT_SERVICES", "false").lower() in {"1", "true", "yes", "on"}:
        from services.split_client import get_json, SplitServiceError
        checks = {"detector": os.environ.get("SPLIT_DETECTOR_URL", "http://vlm-yolo:8001"), "tracker": os.environ.get("SPLIT_TRACKER_URL", "http://vlm-tracking:8002"), "semantic": os.environ.get("SPLIT_SEMANTIC_URL", "http://vlm-qwen:8003")}
        for name, url in checks.items():
            try:
                get_json(f"{url.rstrip('/')}/ready", timeout=0.5)
                dependencies[name] = "ready"
            except SplitServiceError:
                dependencies[name] = "degraded" if name == "semantic" else "unavailable"
    core_ready = dependencies["detector"] in {"ready", "unknown"} and dependencies["tracker"] in {"ready", "unknown"}
    status = "ready" if core_ready and dependencies["semantic"] == "ready" else ("degraded" if core_ready else "unavailable")
    payload = {"schema_version": "observability_contract.v1", "status": status, "dependencies": dependencies, "timestamp": time.time()}
    return JSONResponse(payload, status_code=200 if core_ready else 503)
