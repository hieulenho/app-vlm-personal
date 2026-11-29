import cv2
import numpy as np
from typing import Generator, Optional
import time


class VideoProcessor:
    def __init__(self, source: str, skip_frames: int = 1):
        """
        Initialize video processor
        
        Args:
            source: Video file path or camera URL (RTSP/HTTP)
            skip_frames: Process every Nth frame (1 = all frames)
        """
        self.source = source
        self.skip_frames = skip_frames
        self.cap = None
    
    def open(self) -> bool:
        """Open video source"""
        self.cap = cv2.VideoCapture(self.source)
        return self.cap.isOpened()
    
    def close(self):
        """Close video source"""
        if self.cap is not None:
            self.cap.release()
    
    def get_frame(self) -> Optional[np.ndarray]:
        """Get single frame from video"""
        if self.cap is None or not self.cap.isOpened():
            return None
        
        ret, frame = self.cap.read()
        return frame if ret else None
    
    def process_frames(self, max_frames: Optional[int] = None) -> Generator[np.ndarray, None, None]:
        """
        Generator to process video frames
        
        Args:
            max_frames: Maximum number of frames to process
            
        Yields:
            Video frames as numpy arrays
        """
        if not self.open():
            raise ValueError(f"Could not open video source: {self.source}")
        
        frame_count = 0
        processed_count = 0
        
        try:
            while True:
                ret, frame = self.cap.read()
                
                if not ret:
                    break
                
                # Skip frames
                if frame_count % self.skip_frames == 0:
                    yield frame
                    processed_count += 1
                    
                    if max_frames and processed_count >= max_frames:
                        break
                
                frame_count += 1
        
        finally:
            self.close()
    
    def get_video_info(self) -> dict:
        """Get video metadata"""
        if not self.open():
            return {}
        
        info = {
            'fps': self.cap.get(cv2.CAP_PROP_FPS),
            'width': int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            'height': int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            'frame_count': int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        }
        
        self.close()
        return info


def test_camera_connection(url: str, timeout: int = 10) -> dict:
    """
    Test camera/stream connection
    
    Args:
        url: Camera URL (RTSP/HTTP)
        timeout: Connection timeout in seconds
        
    Returns:
        Dictionary with connection status and info
    """
    start_time = time.time()
    cap = cv2.VideoCapture(url)
    
    if not cap.isOpened():
        return {
            'success': False,
            'error': 'Could not connect to camera',
            'time_elapsed': time.time() - start_time
        }
    
    # Try to read first frame
    ret, frame = cap.read()
    cap.release()
    
    if not ret:
        return {
            'success': False,
            'error': 'Could not read frame from camera',
            'time_elapsed': time.time() - start_time
        }
    
    return {
        'success': True,
        'message': 'Camera connected successfully',
        'time_elapsed': time.time() - start_time,
        'frame_shape': frame.shape
    }


def extract_frames_from_video(video_path: str, num_frames: int = 10) -> list:
    """
    Extract evenly spaced frames from video
    
    Args:
        video_path: Path to video file
        num_frames: Number of frames to extract
        
    Returns:
        List of frames as numpy arrays
    """
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        raise ValueError(f"Could not open video: {video_path}")
    
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frame_indices = np.linspace(0, total_frames - 1, num_frames, dtype=int)
    
    frames = []
    for idx in frame_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = cap.read()
        if ret:
            frames.append(frame)
    
    cap.release()
    return frames

def process_and_annotate_video(input_path: str, output_path: str, detector, skip_frames: int = 2) -> dict:
    """
    Process a video file, draw bounding boxes using the detector, and save to a new video file.
    
    Args:
        input_path: Path to input video
        output_path: Path to save annotated video
        detector: MilitaryObjectDetector instance
        skip_frames: Process every Nth frame (to speed up processing). Intermediate frames retain previous bounding boxes.
        
    Returns:
        dict with processing stats
    """
    import os
    if not os.path.exists(input_path):
        raise ValueError(f"Input video not found: {input_path}")
        
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        raise ValueError(f"Could not open input video: {input_path}")
        
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps == 0 or np.isnan(fps):
        fps = 25.0
        
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    # Try avc1 (H.264) for browser compatibility, fallback to mp4v if needed
    # Browsers prefer avc1 codec for mp4
    fourcc = cv2.VideoWriter_fourcc(*'avc1')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    # If VideoWriter failed to open with avc1, fallback
    if not out.isOpened():
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    frame_count = 0
    processed_count = 0
    last_detections = []
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            # Only run inference on every Nth frame
            if frame_count % skip_frames == 0:
                last_detections = detector.detect_objects(frame)
                processed_count += 1
                
            # Draw detections (either fresh or carried over)
            if last_detections:
                annotated_frame = detector.draw_detections(frame, last_detections)
            else:
                annotated_frame = frame
                
            out.write(annotated_frame)
            frame_count += 1
            
    finally:
        cap.release()
        out.release()
        
    return {
        "success": True,
        "total_frames": frame_count,
        "processed_frames": processed_count,
        "output_path": output_path
    }
