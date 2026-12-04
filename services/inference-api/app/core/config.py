from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # API Settings
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Military Object Detection API"
    VERSION: str = "1.0.0"
    
    # Model Settings
    YOLO_MODEL_PATH: str = "models/yolov8m.pt"
    YOLO_CONFIDENCE: float = 0.5
    YOLO_IOU_THRESHOLD: float = 0.45
    
    # Detection Classes (COCO dataset)
    # Hỗ trợ cả giao thông (0: person, 1: bicycle, 2: car, 3: motorcycle, 5: bus, 7: truck)
    # và mục tiêu quân sự (4: airplane/Aircraft, 8: boat/Warship)
    TARGET_CLASSES: list = [0, 1, 2, 3, 4, 5, 7, 8]
    CLASS_NAMES: dict = {
        0: "Pedestrian",
        1: "Bicycle",
        2: "Car/Vehicle",
        3: "Motorcycle",
        4: "Aircraft",
        5: "Bus",
        7: "Truck/Armored",
        8: "Warship",
    }
    
    # Database Settings (for detection logs)
    DETECTIONS_DB_PATH: str = "data/detections.json"
    DETECTIONS_DIR: str = "data/detections"
    
    # Server Settings
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 1
    
    # CORS Settings
    BACKEND_CORS_ORIGINS: list = ["http://localhost:18080", "http://127.0.0.1:18080", "http://localhost:5028"]
    
    # Video Processing
    MAX_VIDEO_SIZE_MB: int = 100
    MAX_IMAGE_SIZE_MB: int = 20
    MAX_IMAGE_PIXELS: int = 25_000_000
    STREAM_TIMEOUT: int = 30
    
    class Config:
        case_sensitive = True
        env_file = ".env"


settings = Settings()
