r"""
Realtime VLM Tracking & Direct Screen/HDMI Capture Engine powered by F:\Tracking.
Integrates YOLO26 + TrackTrack + asynchronous Qwen3-VL (2B FP16 / 4B 8-bit) semantic worker
into the existing FastAPI backend without altering the Blazor UI layout.
"""

from __future__ import annotations

import base64
from dataclasses import replace
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
import torch
import yaml


def _resolve_tracking_root() -> Path:
    """Locate the Tracking library root (env override, local copy, or F:/Tracking)."""
    candidates = [
        os.environ.get("FOOTBALL_TRACKING_ROOT"),
        os.environ.get("TRACKING_ROOT"),
        str(Path(__file__).resolve().parents[3] / "packages" / "tracking"),
        "/opt/tracking",
    ]
    for item in candidates:
        if item:
            p = Path(item)
            if (p / "src" / "football_tracking").is_dir() and (p / "configs" / "tasks").is_dir():
                return p.resolve()
    raise RuntimeError("Could not locate Tracking library root (src/football_tracking).")


def _resolve_hf_cache_dir() -> Optional[Path]:
    """Find HuggingFace Hub cache containing Qwen3-VL models."""
    candidates = [
        os.environ.get("VLM_MODEL_CACHE"),
        os.environ.get("HF_HUB_CACHE"),
        "/models/hub",
        "/models/vol",
        str(Path(__file__).resolve().parents[4] / "models" / "hub"),
        str(Path.home() / ".cache" / "huggingface" / "hub"),
    ]
    for item in candidates:
        if item:
            p = Path(item)
            if p.is_dir() and any(p.glob("models--Qwen--*")):
                return p.resolve()
    # Return first existing directory or default
    for item in candidates:
        if item and Path(item).is_dir():
            return Path(item).resolve()
    return None


def _ensure_tracking_imports() -> Path:
    root = _resolve_tracking_root()
    src_str = str(root / "src")
    api_root_str = str(Path(__file__).resolve().parents[2])
    if src_str not in sys.path:
        sys.path.insert(0, src_str)
    if api_root_str not in sys.path:
        sys.path.insert(0, api_root_str)
    os.environ["FOOTBALL_TRACKING_ROOT"] = str(root)
    return root


# Mapping traffic & military base classes to Vietnamese display names for the right-hand panel
VIETNAMESE_BASE_NAMES: Dict[str, str] = {
    "car": "Ô tô con",
    "van": "Xe van / khách nhỏ",
    "truck": "Xe tải",
    "bus": "Xe buýt / khách",
    "motorcycle": "Xe máy / mô tô",
    "bicycle": "Xe đạp",
    "pedestrian": "Người đi bộ",
    "person": "Người đi bộ",
    "airplane": "Máy bay quân sự",
    "aircraft": "Máy bay quân sự",
    "boat": "Tàu chiến / tàu thủy",
    "warship": "Tàu chiến",
}

VIETNAMESE_SUBTYPE_NAMES: Dict[str, str] = {
    "sedan": "Sedan",
    "suv": "SUV",
    "crossover": "Crossover",
    "hatchback": "Hatchback",
    "coupe": "Coupe",
    "station wagon": "Station Wagon",
    "convertible": "Convertible",
    "taxi": "Taxi",
    "police car": "Xe cảnh sát",
    "minivan": "Minivan",
    "passenger van": "Xe van chở khách",
    "cargo van": "Xe van chở hàng",
    "ambulance": "Xe cứu thương",
    "camper van": "Camper Van",
    "city bus": "Xe buýt đô thị",
    "coach": "Xe khách đường dài",
    "minibus": "Minibus",
    "school bus": "Xe buýt trường học",
    "double-decker bus": "Xe buýt 2 tầng",
    "pickup truck": "Bán tải (Pickup)",
    "box truck": "Xe tải thùng kín",
    "dump truck": "Xe tải ben",
    "tanker truck": "Xe bồn",
    "tractor-trailer": "Xe đầu kéo container",
    "flatbed truck": "Xe tải sàn phẳng",
    "garbage truck": "Xe chở rác",
    "tow truck": "Xe cứu hộ",
    "cement mixer": "Xe trộn bê tông",
    "fire engine": "Xe cứu hỏa",
    "scooter": "Xe tay ga (Scooter)",
    "moped": "Xe máy nhỏ (Moped)",
    "sport motorcycle": "Mô tô thể thao",
    "cruiser motorcycle": "Mô tô phân khối lớn",
    "commuter motorcycle": "Xe máy phổ thông",
    "touring motorcycle": "Mô tô đường trường",
    "adult pedestrian": "Người đi bộ (người lớn)",
    "child pedestrian": "Người đi bộ (trẻ em)",
    "road worker": "Công nhân giao thông",
    "traffic officer": "Cảnh sát giao thông",
    "road bicycle": "Xe đạp đua",
    "mountain bicycle": "Xe đạp địa hình",
    "city bicycle": "Xe đạp đô thị",
    "cargo bicycle": "Xe đạp chở hàng",
}

VIETNAMESE_COLOR_NAMES: Dict[str, str] = {
    "white": "Trắng",
    "black": "Đen",
    "silver": "Bạc",
    "gray": "Xám",
    "grey": "Xám",
    "red": "Đỏ",
    "blue": "Xanh dương",
    "green": "Xanh lá",
    "yellow": "Vàng",
    "orange": "Cam",
    "brown": "Nâu",
    "beige": "Be",
    "gold": "Vàng kim",
    "purple": "Tím",
    "pink": "Hồng",
    "maroon": "Đỏ sẫm",
}


def _crop_thumbnail_base64(frame: np.ndarray, bbox: List[int], target_width: int = 120) -> str:
    """Crop bbox from BGR frame and return a data:image/jpeg;base64 string."""
    try:
        h, w = frame.shape[:2]
        x1 = max(0, min(w - 1, int(bbox[0])))
        y1 = max(0, min(h - 1, int(bbox[1])))
        x2 = max(x1 + 1, min(w, int(bbox[2])))
        y2 = max(y1 + 1, min(h, int(bbox[3])))
        crop = frame[y1:y2, x1:x2]
        if crop.size == 0:
            return ""
        cw = x2 - x1
        ch = y2 - y1
        out_h = max(1, int(round(target_width * (ch / max(cw, 1)))))
        resized = cv2.resize(crop, (target_width, out_h), interpolation=cv2.INTER_AREA)
        ok, buf = cv2.imencode(".jpg", resized, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
        if not ok:
            return ""
        b64 = base64.b64encode(buf.tobytes()).decode("ascii")
        return f"data:image/jpeg;base64,{b64}"
    except Exception:
        return ""


def _build_display_fields(
    track_id: int,
    base_class: str,
    semantic_row: Optional[Dict[str, Any]],
    semantic_status: str,
) -> Tuple[str, str, str]:
    """
    Build:
      - canvas_label: concise English/VLM label drawn on video canvas (e.g. '#3 white sedan')
      - ten_doi_tuong: rich Vietnamese + VLM title for right-hand object list
      - nhan_badge: short label badge for right-hand object list
    """
    base_lower = (base_class or "vehicle").strip().lower()
    vn_base = VIETNAMESE_BASE_NAMES.get(base_lower, base_class.capitalize())

    if semantic_row and semantic_row.get("accepted"):
        sem_base = str(semantic_row.get("class_label") or base_lower).strip()
        sem_fine = str(semantic_row.get("fine_label") or "unknown").strip()
        fine_accepted = bool(semantic_row.get("fine_accepted")) and sem_fine.lower() not in {"", "unknown", "object"}
        attrs = semantic_row.get("attributes") or {}
        color = str(attrs.get("color") or "").strip()
        has_color = color.lower() not in {"", "unknown"}

        chosen_en = sem_fine if fine_accepted else sem_base
        if chosen_en.lower() == "suv":
            chosen_en = "SUV"
        if has_color and not chosen_en.lower().startswith(color.lower() + " "):
            full_en = f"{color} {chosen_en}"
        else:
            full_en = chosen_en

        vn_base_sem = VIETNAMESE_BASE_NAMES.get(sem_base.lower(), vn_base)
        vn_sub = VIETNAMESE_SUBTYPE_NAMES.get(sem_fine.lower(), sem_fine) if fine_accepted else vn_base_sem
        vn_color = VIETNAMESE_COLOR_NAMES.get(color.lower(), color) if has_color else ""

        if fine_accepted and vn_color:
            ten_doi_tuong = f"{vn_sub} — Màu {vn_color} (ID #{track_id})"
        elif fine_accepted:
            ten_doi_tuong = f"{vn_sub} (ID #{track_id})"
        elif vn_color:
            ten_doi_tuong = f"{vn_base_sem} — Màu {vn_color} (ID #{track_id})"
        else:
            ten_doi_tuong = f"{vn_base_sem} (ID #{track_id})"

        canvas_label = f"#{track_id} {full_en}"
        nhan_badge = full_en
        return canvas_label, ten_doi_tuong, nhan_badge

    # Pending / waiting / base state
    status_tag = " [VLM...]" if semantic_status in {"pending", "waiting"} else ""
    canvas_label = f"#{track_id} {base_lower}{status_tag}"
    ten_doi_tuong = f"{vn_base} (ID #{track_id}){status_tag}"
    nhan_badge = base_lower.capitalize()
    return canvas_label, ten_doi_tuong, nhan_badge


class VlmRealtimeEngine:
    """
    Stateful frame-by-frame YOLO26 + TrackTrack + asynchronous Qwen3-VL engine.
    Works seamlessly with both browser-streamed frames (/api/v1/detect) and
    direct hardware HDMI/USB capture (/api/v1/capture/*).
    """

    def __init__(
        self,
        model_variant: str = "vlm_qwen2b",
        prefer_gpu: bool = True,
        profile_name: str = "traffic_realtime.yaml",
    ) -> None:
        self.tracking_root = _ensure_tracking_imports()
        self.model_variant = model_variant
        self.prefer_gpu = prefer_gpu
        self.profile_name = profile_name
        self.lock = threading.RLock()

        from integration import live_policy
        from integration.files import read_bytes_shared
        from football_tracking.adaptive_tracking import realtime as rt_mod
        from football_tracking.adaptive_tracking.fast_appearance import FastVisualAttributeStore
        from football_tracking.adaptive_tracking.fast_semantics import FastSemanticProposalStore
        from football_tracking.adaptive_tracking.semantic_queue import (
            SemanticCacheView as OriginalCacheView,
            SemanticEventQueue,
        )
        from football_tracking.adaptive_tracking.shot_sampling import OnlineShotChangeDetector
        from football_tracking.detection.detector_factory import create_detector
        from football_tracking.detection.preprocessing import FramePreprocessor
        from football_tracking.task_pipeline.builder import write_task_runtime
        from football_tracking.task_pipeline.config import load_task_pipeline_config
        from football_tracking.tracking.checkpoint_resolver import resolve_detector_checkpoint
        from football_tracking.tracking.class_stabilizer import TrackClassStabilizer
        from football_tracking.tracking.pipeline import (
            all_detections_from_prediction,
            load_tracking_config,
            partition_tracking_detections,
            predict_tracking_frame,
        )
        from football_tracking.tracking.tracker_factory import create_tracker

        self._rt_mod = rt_mod
        self._predict_tracking_frame = predict_tracking_frame
        self._all_detections_from_prediction = all_detections_from_prediction
        self._partition_tracking_detections = partition_tracking_detections

        # Select Qwen model & quantization based on variant
        if "4b" in model_variant.lower():
            self.qwen_model_id = os.environ.get("VLM_MODEL_ID_4B", "Qwen/Qwen3-VL-4B-Instruct")
            self.qwen_quantization = os.environ.get("VLM_QUANTIZATION_4B", "8bit")
            self.qwen_dtype = os.environ.get("VLM_TORCH_DTYPE", "float16")
        else:
            self.qwen_model_id = os.environ.get("VLM_MODEL_ID", "Qwen/Qwen3-VL-2B-Instruct")
            self.qwen_quantization = os.environ.get("VLM_QUANTIZATION", "none")
            self.qwen_dtype = os.environ.get("VLM_TORCH_DTYPE", "float16")

        self.cuda_available = bool(prefer_gpu and torch.cuda.is_available())
        self.device = "cuda:0" if self.cuda_available else "cpu"
        self.semantic_enabled = self.cuda_available and ("yolo26_only" not in model_variant.lower())

        # Prepare session runtime directory
        runtime_base = Path(__file__).resolve().parents[2] / "data" / "vlm_sessions"
        runtime_base.mkdir(parents=True, exist_ok=True)
        self.session_id = f"live_{model_variant}_{int(time.time())}"
        self.session_dir = runtime_base / self.session_id
        self.session_dir.mkdir(parents=True, exist_ok=True)

        # Shared cache view with Windows-safe file reading
        class SharedCacheView(OriginalCacheView):
            def refresh(inner_self) -> bool:
                if inner_self.path is None:
                    return False
                try:
                    modified = inner_self.path.stat().st_mtime_ns
                    if modified == inner_self._mtime_ns:
                        return False
                    payload = json.loads(read_bytes_shared(inner_self.path).decode("utf-8"))
                    labels = {int(row["track_id"]): dict(row) for row in payload.get("tracks", [])}
                except (FileNotFoundError, PermissionError, json.JSONDecodeError):
                    return False
                inner_self.labels, inner_self._mtime_ns = labels, modified
                return True

        self._SharedCacheView = SharedCacheView

        # Load TaskConfig from F:\Tracking
        profile_path = self.tracking_root / "configs" / "tasks" / self.profile_name
        task = load_task_pipeline_config(profile_path)
        task = replace(
            task,
            semantic=replace(
                task.semantic,
                enabled=self.semantic_enabled,
                model_id=self.qwen_model_id,
                quantization=self.qwen_quantization,
                evidence_panel_width=live_policy.PANEL_WIDTH,
                evidence_panel_height=live_policy.PANEL_HEIGHT,
                evidence_context_fraction=0.0,
                max_evidence_images=2,
                crop_padding=0.05,
                minimum_track_age_frames=live_policy.MINIMUM_TRACK_AGE_FRAMES,
                evidence_interval_frames=live_policy.EVIDENCE_INTERVAL_FRAMES,
                evidence_collection_delay_seconds=live_policy.EVIDENCE_COLLECTION_DELAY_SECONDS,
                events_per_frame=live_policy.EVENTS_PER_FRAME,
                event_interval_frames=live_policy.EVENT_INTERVAL_FRAMES,
            ),
        )
        self.task = task

        task_path = self.session_dir / "task.yaml"
        task_payload = yaml.safe_load(task.config_path.read_text(encoding="utf-8"))
        task_payload["semantic"]["enabled"] = self.semantic_enabled
        task_payload["semantic"].update(
            model_id=self.qwen_model_id,
            quantization=self.qwen_quantization,
            evidence_panel_width=live_policy.PANEL_WIDTH,
            evidence_panel_height=live_policy.PANEL_HEIGHT,
            evidence_context_fraction=0.0,
            max_evidence_images=2,
            crop_padding=0.05,
            minimum_track_age_frames=live_policy.MINIMUM_TRACK_AGE_FRAMES,
            evidence_interval_frames=live_policy.EVIDENCE_INTERVAL_FRAMES,
            evidence_collection_delay_seconds=live_policy.EVIDENCE_COLLECTION_DELAY_SECONDS,
            events_per_frame=live_policy.EVENTS_PER_FRAME,
            event_interval_frames=live_policy.EVENT_INTERVAL_FRAMES,
        )
        task_path.write_text(yaml.safe_dump(task_payload, sort_keys=False), encoding="utf-8")

        generated = write_task_runtime(
            config=task,
            output_dir=self.session_dir / "runtime",
            output_video=self.session_dir / "tracked_semantic.mp4",
            device=self.device,
            overwrite=True,
        )
        self.config = load_tracking_config(generated["tracking_config"])
        self.config = rt_mod._with_resolved_device(self.config)

        # Allow resolving YOLO26 checkpoint from shared /models/yolo or F:\Tracking
        from football_tracking.tracking.checkpoint_resolver import identify_checkpoint_type
        checkpoint_root = self.config.project_root
        model_filename = Path(str(self.config.model.get("checkpoint", "yolo26n.pt") if isinstance(self.config.model, dict) else self.config.model)).name
        shared_yolo = Path(os.environ.get("YOLO_MODELS_DIR", str(Path(__file__).resolve().parents[3] / "models" / "yolo")))
        if (shared_yolo / model_filename).is_file():
            checkpoint_path = (shared_yolo / model_filename).resolve()
            checkpoint_type = identify_checkpoint_type(checkpoint_path)
        elif (self.tracking_root / model_filename).is_file():
            checkpoint_path = (self.tracking_root / model_filename).resolve()
            checkpoint_type = identify_checkpoint_type(checkpoint_path)
        else:
            checkpoint = resolve_detector_checkpoint(self.config.model, checkpoint_root)
            checkpoint_path = checkpoint.checkpoint
            checkpoint_type = checkpoint.checkpoint_type
        self.checkpoint_type = checkpoint_type

        self.preprocessor = FramePreprocessor(
            mode=self.config.preprocessing_mode,
            clahe_clip_limit=self.config.clahe_clip_limit,
            clahe_grid_size=self.config.clahe_grid_size,
            low_light_threshold=self.config.low_light_threshold,
        )
        self.detector = create_detector(
            self.config.model,
            checkpoint_path,
            device=self.config.device,
            half=self.config.half and self.cuda_available,
        )
        self.detector.load_model()

        self.tracker = create_tracker(
            self.config.tracker_name,
            self.config.tracker_config,
            device=self.config.device,
        )
        self.tracker.reset()

        self.class_stabilizer = (
            TrackClassStabilizer(
                history_frames=self.config.class_history_frames,
                switch_margin=self.config.class_switch_margin,
            )
            if self.config.stabilize_classes
            else None
        )
        self.fast_semantics = FastSemanticProposalStore()
        self.shot_detector = OnlineShotChangeDetector(
            threshold=0.65,
            min_gap_frames=15,
            check_interval_frames=5,
        )

        self.semantic_cache_path = self.session_dir / "semantic_cache.json"
        self.semantic_queue_dir = self.session_dir / "semantic_queue"
        self.semantic_cache = SharedCacheView(self.semantic_cache_path if self.semantic_enabled else None)
        self.semantic_queue = (
            SemanticEventQueue(
                self.semantic_queue_dir,
                context_id=f"live::{self.session_id}",
                max_pending_events=live_policy.QUEUE_CAPACITY,
                semantic_task=task.semantic_event_payload(),
            )
            if self.semantic_enabled
            else None
        )

        self.frame_index = 0
        self.shot_index = 0
        self.track_first_seen: Dict[int, int] = {}
        self.track_last_seen: Dict[int, int] = {}
        self.track_history: Dict[int, Dict[str, Any]] = {}
        self.worker_process: Optional[subprocess.Popen] = None
        self.worker_log_handle = None

        if self.semantic_enabled:
            self._start_qwen_worker()

    def _start_qwen_worker(self) -> None:
        """Spawn the persistent Qwen-VL background worker for this engine."""
        from integration import live_policy

        request_payload = {
            "source_kind": "camera",
            "source": 0,
            "profile": self.profile_name,
            "semantic_enabled": True,
            "device": self.device,
            "semantic_mode": "live",
        }
        (self.session_dir / "request.json").write_text(
            json.dumps(request_payload, indent=2), encoding="utf-8"
        )

        vlm_config_template = self.tracking_root / "configs" / "semantics" / "dynamic_track.yaml"
        vlm_config = yaml.safe_load(vlm_config_template.read_text(encoding="utf-8")) or {}
        vlm_config.setdefault("model", {}).update(
            model_id=self.qwen_model_id,
            quantization=self.qwen_quantization,
            torch_dtype=self.qwen_dtype,
            image_max_pixels=live_policy.IMAGE_MAX_PIXELS,
            max_new_tokens=live_policy.MAX_NEW_TOKENS,
        )
        vlm_config.setdefault("output", {})["dir"] = str(self.session_dir / "qwen_runtime")
        (self.session_dir / "qwen.yaml").write_text(
            yaml.safe_dump(vlm_config, sort_keys=False), encoding="utf-8"
        )
        (self.semantic_queue_dir / "pending").mkdir(parents=True, exist_ok=True)

        env = os.environ.copy()
        api_root = Path(__file__).resolve().parents[2]
        env["PYTHONPATH"] = os.pathsep.join([str(api_root), str(self.tracking_root / "src")])
        env["FOOTBALL_TRACKING_ROOT"] = str(self.tracking_root)
        env["VLM_MODEL_ID"] = self.qwen_model_id
        env["VLM_QUANTIZATION"] = self.qwen_quantization
        env["VLM_TORCH_DTYPE"] = self.qwen_dtype
        env["PYTHONUNBUFFERED"] = "1"

        hf_cache = _resolve_hf_cache_dir()
        if hf_cache is not None:
            env["VLM_MODEL_CACHE"] = str(hf_cache)
            env["HF_HUB_CACHE"] = str(hf_cache)

        # Find Python executable that has torch + transformers + qwen_vl_utils
        python_exe = self._resolve_worker_python()
        worker_script = api_root / "integration" / "live_worker.py"
        log_path = self.session_dir / "qwen.log"
        self.worker_log_handle = log_path.open("ab")

        print(
            f"[VLM Engine] Spawning Qwen worker ({self.qwen_model_id}, quant={self.qwen_quantization}) "
            f"using {python_exe} -> {log_path}"
        )
        self.worker_process = subprocess.Popen(
            [
                str(python_exe),
                str(worker_script),
                "--tracking-root",
                str(self.tracking_root),
                "--session-dir",
                str(self.session_dir),
                "--parent-pid",
                str(os.getpid()),
            ],
            cwd=str(self.tracking_root),
            env=env,
            stdout=self.worker_log_handle,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

    @staticmethod
    def _resolve_worker_python() -> str:
        """Prefer F:/Tracking/.venv Python on Windows when available, otherwise sys.executable."""
        candidates = [
            os.environ.get("VLM_PYTHON_EXE"),
            str(Path(__file__).resolve().parents[4] / ".venv" / "Scripts" / "python.exe"),
            sys.executable,
        ]
        for item in candidates:
            if item and Path(item).is_file():
                return str(Path(item).resolve())
        return sys.executable

    def reset(self) -> None:
        """Reset tracker state and frame counter (e.g. when switching video or restarting stream)."""
        with self.lock:
            self.tracker.reset()
            if self.class_stabilizer is not None:
                self.class_stabilizer.reset()
            self.fast_semantics.reset()
            self.frame_index = 0
            self.shot_index = 0
            self.track_first_seen.clear()
            self.track_last_seen.clear()
            self.track_history.clear()

    def worker_status(self) -> Dict[str, Any]:
        status_file = self.session_dir / "worker_status.json"
        if status_file.is_file():
            try:
                return json.loads(status_file.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {
            "status": "ready" if (self.session_dir / "worker_ready").exists() else ("loading_qwen" if self.semantic_enabled else "disabled"),
            "model_id": self.qwen_model_id,
            "quantization": self.qwen_quantization,
        }

    def process_frame(self, image: np.ndarray) -> Dict[str, Any]:
        """
        Run one BGR frame through YOLO26 + TrackTrack + asynchronous Qwen-VL semantic cache.
        Returns current frame detections and full session track history.
        """
        from integration.files import write_json

        with self.lock:
            if image is None or image.size == 0:
                return {"detections": [], "all_tracks": [], "worker": self.worker_status()}

            height, width = image.shape[:2]
            self.frame_index += 1
            frame_idx = self.frame_index

            # Check scene cut
            scene_cut, _ = self.shot_detector.update(frame_idx, image)
            if scene_cut:
                if hasattr(self.tracker, "reset_scene"):
                    self.tracker.reset_scene()
                else:
                    self.tracker.reset()
                if self.class_stabilizer is not None:
                    self.class_stabilizer.reset()
                self.fast_semantics.reset()
                self.shot_index += 1

            # 1. Preprocess & Detect
            prep = self.preprocessor.process(image)
            raw = self._predict_tracking_frame(
                self.detector,
                prep.frame,
                self.config,
                preprocessed=True,
            )
            all_dets = self._all_detections_from_prediction(
                raw,
                frame_idx,
                "realtime",
                width,
                height,
                self.config,
                self.checkpoint_type,
            )
            detections, detection_only = self._partition_tracking_detections(
                all_dets,
                self.config.tracker_class_ids,
            )

            # 2. Update TrackTrack multi-object tracker
            tracks = self.tracker.update(
                frame_idx,
                "realtime",
                detections,
                image,
                width,
                height,
            )
            tracks = [
                replace(track, metadata={**track.metadata, "shot_index": self.shot_index})
                for track in tracks
            ]
            if self.class_stabilizer is not None:
                tracks = self.class_stabilizer.update(tracks, frame_idx)
            tracks = self.fast_semantics.update(tracks, detection_only, frame_idx)

            for track in tracks:
                tid = int(track.track_id)
                self.track_first_seen.setdefault(tid, frame_idx)
                self.track_last_seen[tid] = frame_idx

            # 3. Refresh Qwen semantic cache & enqueue eligible tracks
            self.semantic_cache.refresh()
            if self.semantic_queue is not None:
                min_age = self.task.semantic.minimum_track_age_frames
                eligible = [
                    t
                    for t in tracks
                    if frame_idx - self.track_first_seen.get(int(t.track_id), frame_idx) + 1 >= min_age
                ]
                initial, refresh = self.semantic_queue.rank_current_work(
                    eligible,
                    frame_index=frame_idx,
                    first_seen=self.track_first_seen,
                    accepted_track_ids={
                        t.track_id
                        for t in eligible
                        if self.semantic_cache.accepted(t.track_id) is not None
                    },
                    image_width=width,
                    image_height=height,
                )
                events_per_frame = max(1, self.task.semantic.events_per_frame)
                interval_frames = self.task.semantic.event_interval_frames
                for is_initial, candidates in ((True, initial), (False, refresh)):
                    emitted = 0
                    for track in candidates:
                        if emitted >= events_per_frame:
                            break
                        dropped_before = self.semantic_queue.dropped_full
                        sem_row = self.semantic_cache.accepted(track.track_id)
                        accepted = sem_row is not None
                        mult = self._rt_mod._semantic_refresh_multiplier(track, sem_row)
                        ev = self.semantic_queue.enqueue(
                            frame=image,
                            frame_index=frame_idx,
                            track=track,
                            reason="periodic_refresh" if accepted else "unknown_track",
                            minimum_frame_gap=interval_frames * mult,
                        )
                        if ev is not None:
                            emitted += 1
                        elif is_initial and self.semantic_queue.dropped_full > dropped_before:
                            break

            # 4. Decorate tracks with Qwen semantic labels
            pending_ids = self.semantic_queue.pending_track_ids if self.semantic_queue is not None else set()
            decorated = self.semantic_cache.decorate(
                tracks,
                pending_track_ids=pending_ids,
                semantic_enabled=self.semantic_enabled,
            )

            # Write tracks.json so live_worker ActiveBatchGuard knows which tracks are active
            active_rows = []
            current_detections: List[Dict[str, Any]] = []

            for track in decorated:
                tid = int(track.track_id)
                row_dict = track.to_dict()
                x1, y1, x2, y2 = [int(round(v)) for v in row_dict["bbox_xyxy"]]
                bbox = [x1, y1, x2, y2]
                base_cls = str(track.metadata.get("base_detector_class_name") or track.class_name)
                sem_row = self.semantic_cache.accepted(tid)
                sem_status = str(track.metadata.get("semantic_status", "base"))
                if sem_row and sem_row.get("accepted"):
                    sem_status = "accepted"

                canvas_label, ten_doi_tuong, nhan_badge = _build_display_fields(
                    tid, base_cls, sem_row, sem_status
                )
                conf = float(
                    sem_row.get("confidence", track.confidence)
                    if (sem_row and sem_row.get("accepted") and sem_row.get("confidence") is not None)
                    else (track.confidence or 0.85)
                )
                thumb_b64 = _crop_thumbnail_base64(image, bbox)

                det_item: Dict[str, Any] = {
                    "track_id": tid,
                    "bbox": bbox,
                    "confidence": round(conf, 4),
                    "class_id": int(track.class_id),
                    "class_name": canvas_label,
                    "base_class": base_cls,
                    "ten_doi_tuong": ten_doi_tuong,
                    "nhan": nhan_badge,
                    "semantic_status": sem_status,
                    "image_data": thumb_b64,
                }
                if sem_row:
                    det_item["fine_label"] = sem_row.get("fine_label")
                    det_item["attributes"] = sem_row.get("attributes") or {}

                current_detections.append(det_item)
                active_rows.append(
                    {
                        "track_id": tid,
                        "frame_index": frame_idx,
                        "metadata": {"shot_index": self.shot_index},
                    }
                )

                # Update persistent track history (preserve best thumbnail & latest accepted label)
                prev = self.track_history.get(tid)
                best_thumb = thumb_b64 if thumb_b64 else (prev.get("image_data", "") if prev else "")
                hist_item = {
                    **det_item,
                    "image_data": best_thumb,
                    "first_seen_frame": self.track_first_seen.get(tid, frame_idx),
                    "last_seen_frame": frame_idx,
                }
                self.track_history[tid] = hist_item

            # Also refresh any historical tracks whose Qwen label finished after they left the frame
            for tid, hist_item in list(self.track_history.items()):
                sem_row = self.semantic_cache.accepted(tid)
                if sem_row and sem_row.get("accepted") and hist_item.get("semantic_status") != "accepted":
                    canvas_label, ten_doi_tuong, nhan_badge = _build_display_fields(
                        tid, hist_item.get("base_class", "vehicle"), sem_row, "accepted"
                    )
                    hist_item.update(
                        class_name=canvas_label,
                        ten_doi_tuong=ten_doi_tuong,
                        nhan=nhan_badge,
                        semantic_status="accepted",
                        fine_label=sem_row.get("fine_label"),
                        attributes=sem_row.get("attributes") or {},
                    )

            try:
                write_json(
                    self.session_dir / "tracks.json",
                    {
                        "frame_id": frame_idx,
                        "updated_at": time.time(),
                        "source_fps": 30,
                        "detections": active_rows,
                        "history": list(active_rows),
                    },
                )
            except Exception:
                pass

            # Preserve first-seen order so the history remains stable while a
            # realtime session continues; do not reorder accepted/recent rows.
            all_tracks_sorted = sorted(
                self.track_history.values(),
                key=lambda r: (r.get("first_seen_frame", 0), r.get("track_id", 0)),
            )

            return {
                "frame_id": frame_idx,
                "detections": current_detections,
                "all_tracks": all_tracks_sorted,
                "worker": self.worker_status(),
            }

    def close(self) -> None:
        try:
            (self.session_dir / "stop").touch()
            (self.session_dir / "semantic_stop").touch()
            if self.worker_process is not None and self.worker_process.poll() is None:
                self.worker_process.terminate()
                try:
                    self.worker_process.wait(timeout=5)
                except Exception:
                    pass
            if self.worker_log_handle is not None and not self.worker_log_handle.closed:
                self.worker_log_handle.close()
        except Exception:
            pass


class DirectCaptureManager:
    """
    Direct hardware HDMI/USB capture (V4L2 /dev/video0 on Jetson/Linux, DirectShow on Windows)
    or local screen capture — receiving laptop screen as a camera directly without HTTP/RTSP.
    """

    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.lifecycle_lock = threading.RLock()
        self.stop_event = threading.Event()
        self.updated_at: Optional[float] = None
        self.running = False
        self.paused = False
        self.thread: Optional[threading.Thread] = None
        self.source_spec: str | int = 0
        self.model_name: str = "vlm_qwen2b"
        self.use_gpu: bool = True
        self.latest_jpeg: bytes = b""
        self.latest_result: Dict[str, Any] = {
            "success": True,
            "frame_id": 0,
            "detections": [],
            "all_tracks": [],
        }
        self.error: Optional[str] = None
        self.fps: float = 0.0

    @staticmethod
    def list_capture_devices() -> List[Dict[str, Any]]:
        """Enumerate available local V4L2 / DirectShow USB capture devices."""
        devices: List[Dict[str, Any]] = []
        if sys.platform.startswith("linux"):
            for idx in range(8):
                dev_path = Path(f"/dev/video{idx}")
                if dev_path.exists():
                    devices.append(
                        {
                            "index": idx,
                            "id": str(dev_path),
                            "name": f"HDMI / USB Capture ({dev_path})",
                        }
                    )
        else:
            # Windows: check camera indices 0..3 or screen capture
            for idx in range(3):
                devices.append(
                    {
                        "index": idx,
                        "id": str(idx),
                        "name": f"USB / HDMI Capture Device #{idx} (DirectShow)",
                    }
                )
        devices.append(
            {
                "index": 99,
                "id": "screen",
                "name": "Capture Màn hình trực tiếp (Direct Screen Capture)",
            }
        )
        return devices

    def start(
        self,
        source: str | int,
        model_name: str,
        use_gpu: bool,
        detector_getter,
        width: int = 1280,
        height: int = 720,
        fps: int = 30,
    ) -> Dict[str, Any]:
        with self.lifecycle_lock:
            if not self.stop():
                raise RuntimeError("Previous capture is still stopping; retry after it exits.")
            self.stop_event.clear()
            self.paused = False
            self.updated_at = None
            configured_source = os.environ.get("VLM_CAPTURE_SOURCE", "").strip()
            # Windows B uses the native CaptureBridge MJPEG feed. Jetson/Linux keeps
            # the numeric V4L2 source supplied by the compose device mapping.
            resolved_source: str | int = source
            if configured_source and str(source).strip() in {"0", "", "None"}:
                resolved_source = configured_source
            self.source_spec = resolved_source
            self.model_name = model_name
            self.use_gpu = use_gpu
            self.error = None
            self.latest_jpeg = b""
            self.latest_result = {
                "success": False,
                "status": "starting",
                "frame_id": 0,
                "detections": [],
                "all_tracks": [],
            }
            self.running = True
            self.thread = threading.Thread(
                target=self._loop,
                args=(resolved_source, model_name, use_gpu, detector_getter, width, height, fps),
                daemon=True,
            )
            self.thread.start()
            return {
                "status": "running",
                "source": source,
                "model": model_name,
            }

    def stop(self) -> bool:
        with self.lifecycle_lock:
            self.stop_event.set()
            with self.lock:
                self.running = False
                thread = self.thread
            # Never join while holding the publication lock. A blocked hardware read
            # cannot be cancelled reliably; refuse a replacement until it has exited.
            if thread is not None and thread.is_alive():
                thread.join(timeout=2.0)
            stopped = thread is None or not thread.is_alive()
            if stopped:
                self.thread = None
            return stopped

    def pause(self, paused: bool) -> Dict[str, Any]:
        with self.lock:
            self.paused = paused
        return {"success": self.running, "paused": self.paused, "running": self.running}

    def snapshot(self, include_frame: bool = False) -> Dict[str, Any]:
        with self.lock:
            age = None if self.updated_at is None else max(0.0, time.monotonic() - self.updated_at)
            stale = not self.running or age is None or (age > 3.0 and not self.paused) or bool(self.error)
            result = {
                **self.latest_result,
                "running": self.running,
                "paused": self.paused,
                "success": bool(self.latest_result.get("success")) and not stale,
                "error": self.error,
                "stale": stale,
                "frame_age_seconds": age,
            }
            if stale:
                result.update(detections=[], all_tracks=[], count=0)
            if include_frame:
                result["frame_jpeg"] = base64.b64encode(self.latest_jpeg).decode("ascii")
            return result

    def _open_hardware_capture(
        self, source: str | int, width: int, height: int, fps: int
    ):
        _ensure_tracking_imports()
        from football_tracking.video_capture import open_video_capture

        source_text = str(source).strip()
        if source_text.startswith(("http://", "https://")):
            # CaptureBridge exposes latest-frame MJPEG locally to Docker.
            cap = cv2.VideoCapture(source_text)
            return (cap, "mjpeg") if cap.isOpened() else (None, None)
        if not source_text.isdigit() or not 0 <= int(source_text) <= 9:
            raise ValueError("Capture source must be a local camera index 0..9 or a local CaptureBridge URL.")
        src_val = int(source_text)
        for kwargs in (
            {"width": width, "height": height, "fps": float(fps), "fourcc": "MJPG"},
            {"width": width, "height": height},
            {},
        ):
            try:
                cap, backend = open_video_capture(src_val, **kwargs)
                if cap is not None and cap.isOpened():
                    return cap, backend
            except Exception:
                continue
        return None, None

    def _loop(
        self,
        source: str | int,
        model_name: str,
        use_gpu: bool,
        detector_getter,
        width: int,
        height: int,
        fps: int,
    ) -> None:
        cap = None
        try:
            cap, _ = self._open_hardware_capture(source, width, height, fps)
            if cap is None:
                raise RuntimeError(
                    f"Không mở được nguồn capture '{source}'. "
                    "Kiểm tra CaptureBridge/health, HDMI, USB capture và định dạng thiết bị."
                )

            frame_counter = 0
            t0 = time.perf_counter()
            consecutive_failures = 0
            while not self.stop_event.is_set():
                ok, frame = cap.read()
                if not ok or frame is None:
                    consecutive_failures += 1
                    if consecutive_failures >= 30:
                        raise RuntimeError(
                            "Capture không trả khung mới trong 30 lần liên tiếp. "
                            "Kiểm tra CaptureBridge, tín hiệu HDMI hoặc USB capture."
                        )
                    time.sleep(0.05)
                    continue
                consecutive_failures = 0
                # Drain transport while paused so resume sees current HDMI, not buffered frames.
                if self.paused:
                    time.sleep(0.02)
                    continue

                frame_counter += 1
                elapsed = max(1e-6, time.perf_counter() - t0)
                self.fps = round(frame_counter / elapsed, 1)

                # Encode raw frame JPEG for browser display
                ok_jpg, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
                if not ok_jpg:
                    raise RuntimeError("Could not encode capture frame")

                # Run detection (VLM or YOLO)
                try:
                    engine_or_detector = detector_getter(model_name, use_gpu, False)
                    if hasattr(engine_or_detector, "process_frame") and not hasattr(engine_or_detector, "detect_objects"):
                        res = engine_or_detector.process_frame(frame)
                        result = {
                            "success": True,
                            "frame_id": res["frame_id"],
                            "fps": self.fps,
                            "count": len(res["detections"]),
                            "detections": res["detections"],
                            "all_tracks": res["all_tracks"],
                            "worker": res["worker"],
                        }
                    else:
                        dets = engine_or_detector.detect_objects(frame)
                        for d in dets:
                            d["image_data"] = _crop_thumbnail_base64(frame, d["bbox"])
                        result = {
                            "success": True,
                            "frame_id": frame_counter,
                            "fps": self.fps,
                            "count": len(dets),
                            "detections": dets,
                            "all_tracks": dets,
                        }
                    error = None
                except Exception as exc:
                    error = str(exc)
                    result = {"success": False, "frame_id": frame_counter,
                              "detections": [], "all_tracks": [], "count": 0}
                with self.lock:
                    if self.stop_event.is_set():
                        break
                    if self.paused:
                        continue
                    self.latest_jpeg = buf.tobytes()
                    self.latest_result = result
                    self.error = error
                    self.updated_at = time.monotonic()
        except Exception as exc:
            with self.lock:
                self.error = str(exc)
        finally:
            if cap is not None:
                cap.release()
            self.running = False
