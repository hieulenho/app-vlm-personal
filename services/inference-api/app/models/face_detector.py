import cv2
import numpy as np
from ultralytics import YOLO
from typing import List, Tuple, Optional
import os


class MilitaryObjectDetector:
    def __init__(self, model_path: str = "yolov8s.pt", confidence: float = 0.5, target_classes: List[int] = [4, 8]):
        """
        Initialize Military Object Detector with YOLOv8
        
        Args:
            model_path: Path to YOLO model weights
            confidence: Confidence threshold for detection
            target_classes: List of COCO class IDs to detect (4=airplane, 8=boat)
        """
        self.confidence = confidence
        self.target_classes = target_classes
        self.class_names = {4: "Aircraft", 8: "Warship"}
        
        # Load YOLOv8 model
        if os.path.exists(model_path):
            self.model = YOLO(model_path)
            print(f"Loaded model: {model_path}")
        else:
            self.model = YOLO("yolov8s.pt")
            print("Using YOLOv8s model for aircraft and warship detection.")
    
    def detect_objects(self, image: np.ndarray) -> List[dict]:
        """
        Detect aircraft and warships in an image
        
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
                
                # Only keep target classes (aircraft and warships)
                if cls in self.target_classes:
                    detection_info = {
                        "bbox": [int(x1), int(y1), int(x2), int(y2)],
                        "confidence": conf,
                        "class_id": cls,
                        "class_name": self.class_names.get(cls, "Unknown")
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
        colors = {4: (0, 255, 255), 8: (255, 0, 255)}  # Yellow for aircraft, Magenta for warship
        
        for detection in detections:
            x1, y1, x2, y2 = detection["bbox"]
            conf = detection["confidence"]
            class_name = detection["class_name"]
            class_id = detection["class_id"]
            
            # Get color for this class
            color = colors.get(class_id, (0, 255, 0))
            
            # Draw rectangle
            cv2.rectangle(img_copy, (x1, y1), (x2, y2), color, 2)
            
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
