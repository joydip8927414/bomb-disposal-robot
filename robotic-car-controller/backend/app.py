import atexit
import signal
import sys
from dotenv import load_dotenv

load_dotenv()

from flask import Flask
from flask_cors import CORS
from flask_socketio import SocketIO

from config import Config
from routes import register_blueprints
from services.camera_service import camera_service
from services.db_service import add_log, init_db
from services.detection_service import detection_service
from sockets.events import register_socket_events
from utils.exceptions import register_error_handlers
from utils.logger import logger

socketio = SocketIO()


def create_app(start_workers: bool = True, load_yolo: bool = True) -> Flask:
    """Application factory creating configured Flask + Socket.IO instance."""
    app = Flask(__name__)
    app.config.from_object(Config)

    # Restricted CORS origins from environment config
    CORS(app, resources={r"/api/*": {"origins": Config.CORS_ORIGINS}})

    # Register blueprints & centralized error handlers
    register_blueprints(app)
    register_error_handlers(app)

    # Initialize Socket.IO with restricted CORS
    socketio.init_app(
        app,
        cors_allowed_origins=Config.CORS_ORIGINS,
        async_mode="threading",
        ping_timeout=10,
        ping_interval=5,
    )
    stop_telemetry_event = register_socket_events(socketio)

    # Initialize database
    init_db()

    if start_workers:
        camera_service.start()
        detection_service.start()
    elif load_yolo:
        detection_service.load_model()

    def _cleanup():
        stop_telemetry_event.set()
        detection_service.shutdown()
        camera_service.shutdown()

    atexit.register(_cleanup)
    return app


def _register_signal_handlers():
    def _handle_signal(signum, _frame):
        logger.info(f"Received shutdown signal ({signum}). Cleaning up resources...")
        detection_service.shutdown()
        camera_service.shutdown()
        sys.exit(0)

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(sig, _handle_signal)
        except (ValueError, OSError):
            pass


if __name__ == "__main__":
    application = create_app(start_workers=True, load_yolo=True)
    _register_signal_handlers()

    add_log("INFO", "SYSTEM", "Robotics Command Center Backend initialized")
    add_log("INFO", "SIMULATION", "Simulation mode ACTIVE (Physical motors & arm disconnected)")
    add_log("INFO", "VISION", f"YOLO26 model {Config.MODEL_NAME} ready; ESP32-CAM target: {Config.CAMERA_URL}")

    logger.info(f"Starting Robotics Backend Server on http://{Config.HOST}:{Config.PORT}")
    socketio.run(
        application,
        host=Config.HOST,
        port=Config.PORT,
        debug=Config.DEBUG,
        allow_unsafe_werkzeug=True,
    )
