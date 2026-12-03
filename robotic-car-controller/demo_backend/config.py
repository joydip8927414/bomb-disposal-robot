import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
REPO_BACKEND_DIR = BASE_DIR.parent / "backend"


def _parse_bool(value: str, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in ("true", "1", "yes", "t")


def build_demo_cors_origins(extra_origins: str = "") -> list[str]:
    """Builds strict explicit CORS origin allowlist (never allows wildcard '*')."""
    defaults = [
        "https://bomb-disposal-robot.joydip8927414.workers.dev",
        "http://localhost:5173",
    ]
    candidates = defaults + [o for o in extra_origins.split(",") if o.strip()]
    origins = []
    for item in candidates:
        cleaned = item.strip().rstrip("/")
        if cleaned and cleaned != "*" and cleaned not in origins:
            origins.append(cleaned)
    return origins


class DemoConfig:
    SECRET_KEY = os.getenv("DEMO_SECRET_KEY", "edu-rover-demo-session-key")
    DEBUG = _parse_bool(os.getenv("FLASK_DEBUG", "false"), default=False)
    HOST = os.getenv("DEMO_HOST", "127.0.0.1")
    PORT = int(os.getenv("DEMO_PORT", "5050"))

    # Authentication (Token stored strictly in local gitignored .env)
    DEMO_AUTH_ENABLED = _parse_bool(os.getenv("DEMO_AUTH_ENABLED", "true"), default=True)
    DEMO_AUTH_TOKEN = os.getenv("DEMO_AUTH_TOKEN", "").strip()

    # Strict explicit CORS allowlist (no wildcard '*')
    CORS_ORIGINS = build_demo_cors_origins(os.getenv("DEMO_CORS_ORIGINS", ""))

    # Isolated prerecorded demo media (never connects to ESP32-CAM robotic network)
    DEMO_SOURCE = os.getenv("DEMO_SOURCE", "prerecorded").strip()
    DEMO_MEDIA_PATH = os.getenv(
        "DEMO_MEDIA_PATH",
        str(BASE_DIR / "media" / "classroom_demo.mp4"),
    )
    DEMO_PLAYBACK_FPS = float(os.getenv("DEMO_PLAYBACK_FPS", "8.0"))
    JPEG_QUALITY = int(os.getenv("DEMO_JPEG_QUALITY", "75"))

    # Pretrained harmless YOLO26n model (read-only reference to existing weights)
    _raw_model = os.getenv("DEMO_MODEL_PATH", "yolo26n.pt")
    _shared_model = REPO_BACKEND_DIR / "models" / _raw_model
    MODEL_PATH = str(_shared_model) if _shared_model.exists() else _raw_model
    MODEL_NAME = os.path.basename(_raw_model)
    DETECTION_CONFIDENCE = float(os.getenv("DEMO_CONFIDENCE", "0.5"))
    INFERENCE_SIZE = int(os.getenv("DEMO_INFERENCE_SIZE", "320"))
    DEVICE = os.getenv("DEMO_DEVICE", "cpu")

    # Safety & isolation guarantees
    SIMULATION_MODE = True
    READ_ONLY_MODE = True
    TELEMETRY_INTERVAL_MS = 250
