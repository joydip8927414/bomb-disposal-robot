import os
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _parse_bool(value: str, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in ("true", "1", "yes", "t")


def build_cors_origins(
    frontend_url: str,
    extra_origins: str = "",
    origin_regex: str = "",
) -> list:
    """Builds normalized allowed origins preserving local Vite dev origins alongside deployed hosts."""
    candidates = [
        frontend_url,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        *extra_origins.split(","),
    ]
    origins = list(dict.fromkeys(
        o.strip().rstrip("/") for o in candidates if o and o.strip()
    ))
    if origin_regex and origin_regex.strip():
        origins.append(re.compile(origin_regex.strip()))
    return origins


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "eod-edu-robotics-secret-key-2026")
    DEBUG = _parse_bool(os.getenv("FLASK_DEBUG", "false"), default=False)
    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", "5000"))

    # Restricted CORS Origins
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
    _extra_origins = os.getenv("CORS_ORIGINS", "")
    _origin_regex = os.getenv("CORS_ORIGIN_REGEX", "")
    CORS_ORIGINS = build_cors_origins(FRONTEND_URL, _extra_origins, _origin_regex)

    # ESP32-CAM Settings
    CAMERA_URL = os.getenv("CAMERA_URL", "http://10.214.228.107:81/stream")
    CAMERA_CONNECT_TIMEOUT = float(os.getenv("CAMERA_CONNECT_TIMEOUT", "3.0"))
    CAMERA_READ_TIMEOUT = float(os.getenv("CAMERA_READ_TIMEOUT", "5.0"))
    CAMERA_RECONNECT_INTERVAL = float(os.getenv("CAMERA_RECONNECT_INTERVAL", "3.0"))
    JPEG_QUALITY = int(os.getenv("JPEG_QUALITY", "75"))

    # Pretrained YOLO26n Inference Settings (80 COCO classes)
    _raw_model_path = os.getenv("MODEL_PATH", "yolo26n.pt")
    _candidate_model = BASE_DIR / "models" / _raw_model_path
    MODEL_PATH = str(_candidate_model) if _candidate_model.exists() else _raw_model_path
    MODEL_NAME = os.path.basename(_raw_model_path)
    DETECTION_CONFIDENCE = float(os.getenv("DETECTION_CONFIDENCE", "0.5"))
    INFERENCE_SIZE = int(os.getenv("INFERENCE_SIZE", "320"))
    DEVICE = os.getenv("DEVICE", "cpu")

    # Separate Custom Educational Demonstration Prop Model & Dataset
    _raw_custom_model = os.getenv("CUSTOM_MODEL_PATH", "demo_props_yolo26n.pt")
    _candidate_custom = BASE_DIR / "models" / _raw_custom_model
    CUSTOM_MODEL_PATH = str(_candidate_custom)
    CUSTOM_MODEL_NAME = os.path.basename(_raw_custom_model)
    DEMO_DATASET_DIR = str(BASE_DIR / "datasets" / "demo_props")

    # Simulation Mode (Motors & Arm only)
    SIMULATION_MODE = _parse_bool(os.getenv("SIMULATION_MODE", "true"), default=True)

    # Logging & Persistence
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
    LOG_DIR = str(BASE_DIR / "logs")
    LOG_FILE = str(BASE_DIR / "logs" / "backend.log")
    DATABASE_PATH = str(BASE_DIR / "instance" / "robot_logs.db")

    # Telemetry
    TELEMETRY_INTERVAL_MS = int(os.getenv("TELEMETRY_INTERVAL_MS", "250"))
