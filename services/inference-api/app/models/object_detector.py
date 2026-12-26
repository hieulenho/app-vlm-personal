import cv2
import numpy as np
from ultralytics import YOLO
from typing import List, Sequence, Tuple
import os
import torch
import importlib.util

from ..core.config import ROAD_TRAFFIC_COCO_CLASSES, settings


class YoloObjectDetector:
    def __init__(
        self,
        model_path: str = "yolov8m.pt",
        confidence: float = 0.5,
        target_classes: Sequence[int] | None = ROAD_TRAFFIC_COCO_CLASSES,
        prefer_gpu: bool = False,
        use_tensorrt: bool = False,
        trt_fp16: bool = True,
    ):
        """
        Initialize the YOLOv8 object detector
        
        Args:
            model_path: Path to YOLO model weights
            confidence: Confidence threshold for detection
            target_classes: COCO class IDs to detect; an empty sequence or None allows all classes
        """
        self.confidence = confidence
        self.target_classes = target_classes
        self.class_names = settings.CLASS_NAMES
        self.prefer_gpu = prefer_gpu
        self.use_tensorrt = use_tensorrt
        self.trt_fp16 = trt_fp16
        self.device = self._select_device(prefer_gpu=self.prefer_gpu)
        
        # Resolve model path/name:
        # - Check shared /models/yolo or D:\APP_VLM\models\yolo first
        # - Otherwise check CWD or let Ultralytics resolve
        model_to_load = model_path
        if not os.path.exists(model_to_load):
            basename = os.path.basename(model_to_load)
            shared_candidates = [
                os.path.join(os.environ.get("YOLO_MODELS_DIR", "/models/yolo"), basename),
                os.path.join(os.path.dirname(__file__), "..", "..", "..", "models", "yolo", basename),
                os.path.join(os.path.dirname(__file__), "..", "..", "tracking", basename),
                basename,
            ]
            for cand in shared_candidates:
                if cand and os.path.exists(cand):
                    model_to_load = os.path.abspath(cand)
                    break

        # Resolve runtime artifact (TensorRT engine when requested and available)
        runtime_model, runtime_type = self._resolve_runtime_model(model_to_load)

        # Load YOLO model/engine
        self.model = YOLO(runtime_model)
        print(f"Loaded model artifact: {runtime_model} (type={runtime_type})")

        # YOLO .pt model can be moved to CPU/GPU. TensorRT .engine is GPU-only runtime.
        if runtime_type != "engine":
            self.model.to(self.device)
        elif self.device == "cpu":
            print("TensorRT requested but device resolved to CPU. Falling back should have occurred earlier.")

        print(f"Using device: {self.device}")

    @staticmethod
    def _select_device(prefer_gpu: bool = False) -> str:
        """
        Select the best runtime device.

        - Use CUDA when available and supported by current PyTorch build.
        - Fallback to CPU automatically when CUDA is unavailable/incompatible.
        """
        try:
            if not prefer_gpu:
                return "cpu"

            if not torch.cuda.is_available():
                return "cpu"

            major, minor = torch.cuda.get_device_capability(0)
            current_sm = f"sm_{major}{minor}"
            supported_sms = set(torch.cuda.get_arch_list() or [])

            # Guard against "no kernel image is available for execution on the device"
            if supported_sms and current_sm not in supported_sms:
                print(
                    f"CUDA GPU arch {current_sm} is not supported by this PyTorch build "
                    f"({sorted(supported_sms)}). Falling back to CPU."
                )
                return "cpu"

            return "cuda:0"
        except Exception as ex:
            print(f"Device auto-detection failed ({ex}). Falling back to CPU.")
            return "cpu"

    def _resolve_runtime_model(self, model_to_load: str) -> Tuple[str, str]:
        """
        Decide which runtime artifact to load:
        - .pt (default)
        - TensorRT .engine when requested and feasible
        """
        if not self.use_tensorrt:
            return model_to_load, "pt"

        if self.device == "cpu":
            print("TensorRT requested but GPU is unavailable/incompatible. Using PyTorch model instead.")
            return model_to_load, "pt"

        # Avoid long blocking auto-install/export attempts when required packages are missing.
        # Ultralytics TensorRT export needs these Python modules at minimum.
        missing_modules = [
            m for m in ("onnx", "onnxslim", "onnxruntime")
            if importlib.util.find_spec(m) is None
        ]
        if missing_modules:
            print(
                "TensorRT requested but missing dependencies "
                f"{missing_modules}. Falling back to PyTorch model."
            )
            return model_to_load, "pt"

        try:
            os.makedirs("engines", exist_ok=True)

            model_stem = os.path.splitext(os.path.basename(model_to_load))[0]
            precision = "fp16" if self.trt_fp16 else "fp32"
            engine_path = os.path.join("engines", f"{model_stem}_{precision}.engine")

            if os.path.exists(engine_path):
                print(f"Using cached TensorRT engine: {engine_path}")
                return engine_path, "engine"

            print("TensorRT engine not found. Exporting from PyTorch weights...")
            exporter = YOLO(model_to_load)
            exported_path = exporter.export(
                format="engine",
                device=0,
                half=self.trt_fp16,
                simplify=True,
                workspace=4,
            )

            # Move/copy exported engine into deterministic cache path if needed
            exported_path = str(exported_path)
            if os.path.abspath(exported_path) != os.path.abspath(engine_path):
                try:
                    import shutil
                    shutil.copy2(exported_path, engine_path)
                except Exception:
                    engine_path = exported_path

            print(f"TensorRT engine ready: {engine_path}")
            return engine_path, "engine"

        except Exception as ex:
            print(f"TensorRT export/load failed ({ex}). Falling back to PyTorch model.")
            return model_to_load, "pt"
    
    def detect_objects(self, image: np.ndarray) -> List[dict]:
        """
        Detect objects in an image
        
        Args:
            image: Input image as numpy array (BGR format)
            
        Returns:
            List of dictionaries containing object bounding boxes, confidence scores, and class labels
        """
        results = self.model(image, conf=self.confidence, verbose=False)
        
        detections = []
        for result in results:
            boxes = result.boxes
            for box in boxes:
                # Get coordinates
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                conf = float(box.conf[0])
                cls = int(box.cls[0])
                
                # Only keep target classes if specified
                if not self.target_classes or cls in self.target_classes:
                    # Get class name from model if available
                    class_name = "Unknown"
                    if hasattr(self.model, 'names') and cls in self.model.names:
                        class_name = self.model.names[cls]
                    else:
                        class_name = self.class_names.get(cls, f"Class_{cls}")
                        
                    detection_info = {
                        "bbox": [int(x1), int(y1), int(x2), int(y2)],
                        "confidence": conf,
                        "class_id": cls,
                        "class_name": class_name
                    }
                    detections.append(detection_info)
        
        return detections
    
    def detect_from_file(self, image_path: str) -> Tuple[np.ndarray, List[dict]]:
        """
        Detect objects from an image file
        
        Args:
            image_path: Path to image file
            
        Returns:
            Tuple of (image, detections)
        """
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not read image from {image_path}")
        
        detections = self.detect_objects(image)
        return image, detections
    
    def draw_detections(self, image: np.ndarray, detections: List[dict]) -> np.ndarray:
        """
        Draw bounding boxes on detected objects
        
        Args:
            image: Input image
            detections: List of detection dictionaries
            
        Returns:
            Image with drawn bounding boxes
        """
        img_copy = image.copy()
        
        # Define colors for different classes
        colors = {
            4: (0, 255, 255),    # Yellow for aircraft
            8: (255, 0, 255)     # Magenta for boats
        }
        
        for detection in detections:
            x1, y1, x2, y2 = detection["bbox"]
            conf = detection["confidence"]
            class_name = detection["class_name"]
            class_id = detection["class_id"]
            
            # Get color for this class
            color = colors.get(class_id, (0, 255, 0))
            
            # Draw rectangle
            cv2.rectangle(img_copy, (x1, y1), (x2, y2), color, 3)
            
            # Draw label with confidence
            label = f"{class_name}: {conf:.2f}"
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
            
            # Draw background for text
            cv2.rectangle(img_copy, (x1, y1 - label_size[1] - 10), 
                         (x1 + label_size[0], y1), color, -1)
            
            # Draw text
            cv2.putText(img_copy, label, (x1, y1 - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
        
        return img_copy
