import cv2
import numpy as np
from PIL import Image
import io
from typing import Optional


def read_image_from_bytes(image_bytes: bytes, *, max_bytes: int | None = None, max_pixels: int | None = None) -> np.ndarray:
    """
    Read image from bytes
    
    Args:
        image_bytes: Image data in bytes
        
    Returns:
        Image as numpy array (BGR format)
    """
    if max_bytes is not None and len(image_bytes) > max_bytes:
        raise ValueError("image exceeds configured size limit")
    nparr = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if image is None:
        raise ValueError("Could not decode image")
    if max_pixels is not None and image.shape[0] * image.shape[1] > max_pixels:
        raise ValueError("image dimensions exceed configured pixel limit")
    return image


def encode_image_to_bytes(image: np.ndarray, format: str = 'jpg', quality: int = 95) -> bytes:
    """
    Encode image to bytes
    
    Args:
        image: Image as numpy array
        format: Output format ('jpg' or 'png')
        quality: JPEG quality (1-100)
        
    Returns:
        Image as bytes
    """
    if format.lower() == 'jpg' or format.lower() == 'jpeg':
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
        ext = '.jpg'
    else:
        encode_param = []
        ext = '.png'
    
    success, encoded_image = cv2.imencode(ext, image, encode_param)
    
    if not success:
        raise ValueError("Could not encode image")
    
    return encoded_image.tobytes()


def resize_image(image: np.ndarray, max_size: int = 1280) -> np.ndarray:
    """
    Resize image while maintaining aspect ratio
    
    Args:
        image: Input image
        max_size: Maximum dimension size
        
    Returns:
        Resized image
    """
    h, w = image.shape[:2]
    
    if max(h, w) <= max_size:
        return image
    
    if h > w:
        new_h = max_size
        new_w = int(w * (max_size / h))
    else:
        new_w = max_size
        new_h = int(h * (max_size / w))
    
    resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
    return resized


def crop_face(image: np.ndarray, bbox: list, padding: float = 0.2) -> np.ndarray:
    """
    Crop face region from image with padding
    
    Args:
        image: Input image
        bbox: Bounding box [x1, y1, x2, y2]
        padding: Padding ratio (0.2 = 20% padding)
        
    Returns:
        Cropped face image
    """
    h, w = image.shape[:2]
    x1, y1, x2, y2 = bbox
    
    # Calculate padding
    face_w = x2 - x1
    face_h = y2 - y1
    pad_w = int(face_w * padding)
    pad_h = int(face_h * padding)
    
    # Apply padding with boundary checks
    x1 = max(0, x1 - pad_w)
    y1 = max(0, y1 - pad_h)
    x2 = min(w, x2 + pad_w)
    y2 = min(h, y2 + pad_h)
    
    # Crop
    face_crop = image[y1:y2, x1:x2]
    return face_crop


def draw_results(image: np.ndarray, results: list) -> np.ndarray:
    """
    Draw face detection and recognition results on image
    
    Args:
        image: Input image
        results: List of detection/recognition results
        
    Returns:
        Image with drawn annotations
    """
    img_copy = image.copy()
    
    for result in results:
        bbox = result.get('bbox', [])
        if len(bbox) != 4:
            continue
        
        x1, y1, x2, y2 = map(int, bbox)
        name = result.get('name', 'Unknown')
        confidence = result.get('confidence', 0.0)
        recognized = result.get('recognized', False)
        
        # Choose color based on recognition status
        color = (0, 255, 0) if recognized else (0, 0, 255)
        
        # Draw rectangle
        cv2.rectangle(img_copy, (x1, y1), (x2, y2), color, 2)
        
        # Draw label
        label = f"{name}: {confidence:.2f}"
        (label_w, label_h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
        cv2.rectangle(img_copy, (x1, y1 - label_h - 10), (x1 + label_w, y1), color, -1)
        cv2.putText(img_copy, label, (x1, y1 - 5),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    
    return img_copy
