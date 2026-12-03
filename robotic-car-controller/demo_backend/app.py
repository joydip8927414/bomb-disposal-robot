import atexit
from collections import deque
from datetime import datetime, timezone
import os
import sys
import threading
import time
import cv2
from dotenv import load_dotenv

load_dotenv()

DEMO_DIR = os.path.dirname(os.path.abspath(__file__))
if DEMO_DIR not in sys.path:
    sys.path.insert(0, DEMO_DIR)
REPO_BACKEND_DIR = os.path.abspath(os.path.join(DEMO_DIR, "..", "backend"))
if REPO_BACKEND_DIR not in sys.path:
    sys.path.append(REPO_BACKEND_DIR)

from flask import Flask, Response, jsonify, request
from flask_cors import CORS
from flask_socketio import SocketIO, emit
from auth import is_token_valid, require_demo_auth
from config import DemoConfig
from demo_camera import demo_camera
from demo_detection import demo_detection
from demo_simulation import demo_sim
from utils.validators import (
    validate_arm_command,
    validate_car_command,
    validate_joystick_command,
)

demo_socketio = SocketIO()


def _readonly_error():
    return (
        jsonify({
            "success": False,
            "code": "READ_ONLY_DEMO",
            "error": "Read-only online demonstration mode: persistent configuration, hardware stream URLs, custom hazard models, and logs cannot be modified.",
            "read_only": True,
            "demo_mode": True,
        }),
        403,
    )


def create_demo_app(start_workers: bool = True, load_yolo: bool = True) -> Flask:
    """Application factory for the isolated read-only online demonstration service."""
    app = Flask(__name__)
    app.config.from_object(DemoConfig)
    started_at = time.time()

    CORS(app, resources={r"/api/*": {"origins": DemoConfig.CORS_ORIGINS}})

    demo_logs = [
        {
            "id": 1,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": "INFO",
            "category": "SYSTEM",
            "message": "Isolated Read-Only Online Demonstration Service initialized",
            "details": None,
        },
        {
            "id": 2,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": "INFO",
            "category": "SAFETY",
            "message": "Simulation-only mode active (physical rover hardware and ESP32-CAM isolated)",
            "details": None,
        },
    ]
    telemetry_history = deque(maxlen=60)
    stop_emitter = threading.Event()
    emitter_lock = threading.Lock()
    emitter_thread = None

    def _snapshot():
        snap = demo_sim.step_and_get_telemetry()
        cam = demo_camera.get_status()
        snap["timestamp"] = datetime.now(timezone.utc).strftime("%H:%M:%S")
        snap["connectivity"] = {
            "wifi_status": "DEMO_STREAM" if cam["connected"] else "OFFLINE",
            "camera_connected": cam["connected"],
            "fps": cam["fps"],
        }
        telemetry_history.append(snap)
        return snap

    # ---------------- Health & System ----------------
    @app.route("/api/health", methods=["GET"])
    @require_demo_auth
    def health():
        return jsonify({
            "success": True,
            "status": "healthy",
            "service": "Rover Command Center — Online Demonstration Service",
            "version": "2.1.0-demo",
            "uptime_seconds": round(time.time() - started_at, 1),
            "demo_mode": True,
            "read_only": True,
            "simulation_mode": True,
            "model_loaded": demo_detection.model_loaded,
            "model_name": demo_detection.model_name,
            "safety": {
                "simulation_only": True,
                "physical_actuators_connected": False,
                "target_use": "Prerecorded Harmless Classroom Demonstration Only",
            },
        }), 200

    @app.route("/api/system/status", methods=["GET"])
    @require_demo_auth
    def system_status():
        return jsonify({
            "success": True,
            "system": {
                "status": "online",
                "demo_mode": True,
                "read_only": True,
                "simulation_mode": True,
                "physical_actuators_connected": False,
                "cors_origins": DemoConfig.CORS_ORIGINS,
                "uptime_seconds": round(time.time() - started_at, 1),
            },
            "camera": demo_camera.get_status(),
            "detection": demo_detection.get_metrics(),
            "simulation": {
                "car_direction": demo_sim.car_sim.direction,
                "car_speed": demo_sim.car_sim.speed,
                "emergency_stop": demo_sim.car_sim.emergency_stop,
                "arm_joints": demo_sim.arm_sim.get_state()["joints"],
            },
        }), 200

    # ---------------- Demo Video & YOLO26n Vision ----------------
    @app.route("/api/camera/status", methods=["GET"])
    @require_demo_auth
    def camera_status():
        status = demo_camera.get_status()
        return jsonify({
            "success": True,
            "inference_active": bool(status["enabled"] and status["connected"] and demo_detection.model_loaded),
            **status,
        }), 200

    @app.route("/api/camera/start", methods=["POST"])
    @require_demo_auth
    def camera_start():
        status = demo_camera.enable()
        return jsonify({"success": True, "message": "Demonstration playback enabled.", **status}), 200

    @app.route("/api/camera/stop", methods=["POST"])
    @require_demo_auth
    def camera_stop():
        status = demo_camera.disable()
        return jsonify({"success": True, "message": "Demonstration playback paused.", **status}), 200

    @app.route("/api/camera/stream", methods=["GET"])
    @require_demo_auth
    def raw_stream():
        if not demo_camera.enabled or not demo_camera.is_connected:
            return jsonify({"success": False, "code": "CAMERA_UNAVAILABLE", "error": "Demonstration stream is disabled or unavailable"}), 503
        return Response(
            demo_camera.generate_raw_mjpeg_stream(),
            mimetype="multipart/x-mixed-replace; boundary=frame",
        )

    @app.route("/api/camera/processed-stream", methods=["GET"])
    @require_demo_auth
    def processed_stream():
        if not demo_camera.enabled or not demo_camera.is_connected:
            return jsonify({"success": False, "code": "CAMERA_UNAVAILABLE", "error": "Demonstration stream is disabled or unavailable"}), 503
        return Response(
            demo_detection.generate_processed_mjpeg_stream(),
            mimetype="multipart/x-mixed-replace; boundary=frame",
        )

    @app.route("/api/camera/snapshot", methods=["GET"])
    @require_demo_auth
    def snapshot():
        processed = request.args.get("processed", "true").lower() != "false"
        if not demo_camera.enabled or not demo_camera.is_connected:
            return jsonify({"success": False, "code": "CAMERA_UNAVAILABLE", "error": "Demonstration stream is disabled or unavailable"}), 503
        frame, _ = (
            demo_detection.get_latest_annotated_frame()
            if processed
            else demo_camera.get_latest_frame()
        )
        if frame is None:
            frame, _ = demo_camera.get_latest_frame()
        if frame is None:
            return jsonify({"success": False, "code": "CAMERA_UNAVAILABLE", "error": "No demonstration frame ready"}), 503
        ok, jpg = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
        if not ok:
            return jsonify({"success": False, "error": "Failed to encode snapshot"}), 500
        return Response(jpg.tobytes(), mimetype="image/jpeg")

    @app.route("/api/camera/detections", methods=["GET"])
    @require_demo_auth
    def detections():
        payload = demo_detection.get_detections()
        return jsonify({
            "success": True,
            "camera_enabled": demo_camera.enabled,
            "camera_connected": demo_camera.is_connected,
            "demo_mode": True,
            **payload,
        }), 200

    @app.route("/api/camera/metrics", methods=["GET"])
    @require_demo_auth
    def metrics():
        return jsonify({"success": True, **demo_detection.get_metrics()}), 200

    @app.route("/api/camera/dataset/status", methods=["GET"])
    @require_demo_auth
    def dataset_status():
        return jsonify({
            "success": True,
            "dataset_ready": False,
            "custom_model_available": False,
            "demo_mode": True,
            "read_only": True,
            "missing_requirements": [
                "Disabled in online demonstration mode (pretrained harmless COCO classes only)."
            ],
            "last_evaluation": None,
        }), 200

    # Strictly block persistent settings/URL/model mutations in read-only online demo
    @app.route("/api/camera/settings", methods=["POST"])
    @app.route("/api/camera/settings/reset", methods=["POST"])
    @app.route("/api/camera/reconnect", methods=["POST"])
    @app.route("/api/camera/model-mode", methods=["POST"])
    @require_demo_auth
    def readonly_camera_mutation():
        return _readonly_error()

    # ---------------- Simulation-Only Rover & Arm Controls ----------------
    @app.route("/api/simulation/status", methods=["GET"])
    @require_demo_auth
    def simulation_status():
        return jsonify({"success": True, **demo_sim.get_status()}), 200

    @app.route("/api/simulation/control", methods=["POST"])
    @require_demo_auth
    def simulation_control():
        data = request.get_json(silent=True) or {}
        target = data.get("type")
        if not target:
            if "direction" in data:
                target = "car"
            elif "x" in data and "y" in data:
                target = "joystick"
            elif "preset" in data:
                target = "arm_preset"
            elif any(k in data for k in ("base", "shoulder", "elbow", "gripper")):
                target = "arm"

        if target == "reset":
            return jsonify({"success": True, "action": "reset", "state": demo_sim.reset_all()}), 200

        status = demo_sim.get_status()
        if status["car"]["emergency_stop"] and target in ("car", "joystick", "arm", "arm_preset"):
            return jsonify({"success": False, "code": "SIMULATION_LOCKED", "error": "Emergency stop is active"}), 409

        if target == "car":
            ok, err = validate_car_command(data)
            if not ok:
                return jsonify({"success": False, "code": "VALIDATION_ERROR", "error": err}), 400
            return jsonify({"success": True, "type": "car", "state": demo_sim.move_car(data["direction"], data.get("speed", 150))}), 200
        if target == "joystick":
            ok, err = validate_joystick_command(data)
            if not ok:
                return jsonify({"success": False, "code": "VALIDATION_ERROR", "error": err}), 400
            return jsonify({"success": True, "type": "joystick", "state": demo_sim.move_joystick(float(data["x"]), float(data["y"]))}), 200
        if target == "arm":
            ok, err = validate_arm_command(data)
            if not ok:
                return jsonify({"success": False, "code": "VALIDATION_ERROR", "error": err}), 400
            return jsonify({
                "success": True,
                "type": "arm",
                "state": demo_sim.move_arm(
                    base=data.get("base"),
                    shoulder=data.get("shoulder"),
                    elbow=data.get("elbow"),
                    gripper=data.get("gripper"),
                ),
            }), 200
        if target == "arm_preset":
            st = demo_sim.apply_arm_preset(data.get("preset"))
            if st is None:
                return jsonify({"success": False, "code": "VALIDATION_ERROR", "error": "Invalid preset"}), 400
            return jsonify({"success": True, "type": "arm_preset", "state": st}), 200

        return jsonify({"success": False, "code": "VALIDATION_ERROR", "error": "Invalid simulation command"}), 400

    @app.route("/api/simulation/stop", methods=["POST"])
    @require_demo_auth
    def simulation_stop():
        data = request.get_json(silent=True) or {}
        action = data.get("action", "trigger")
        if action == "reset":
            st = demo_sim.reset_emergency_stop()
            demo_socketio.emit("emergency_stop_alert", {"active": False, "demo_mode": True})
            return jsonify({"success": True, "emergency_stop": False, "state": st}), 200
        st = demo_sim.emergency_stop()
        demo_socketio.emit("emergency_stop_alert", {"active": True, "demo_mode": True})
        return jsonify({"success": True, "emergency_stop": True, "state": st}), 200

    # ---------------- Telemetry & Read-Only Logs ----------------
    @app.route("/api/telemetry", methods=["GET"])
    @app.route("/api/telemetry/current", methods=["GET"])
    @require_demo_auth
    def telemetry_current():
        return jsonify({"success": True, "data": _snapshot(), "demo_mode": True}), 200

    @app.route("/api/telemetry/history", methods=["GET"])
    @require_demo_auth
    def telemetry_history_route():
        if not telemetry_history:
            _snapshot()
        return jsonify({"success": True, "history": list(telemetry_history), "demo_mode": True}), 200

    @app.route("/api/logs", methods=["GET"])
    @require_demo_auth
    def logs_get():
        return jsonify({"success": True, "logs": demo_logs, "read_only": True}), 200

    @app.route("/api/logs", methods=["POST", "DELETE"])
    @require_demo_auth
    def logs_readonly():
        return _readonly_error()

    # ---------------- Socket.IO (Authenticated + Simulation Only) ----------------
    demo_socketio.init_app(
        app,
        cors_allowed_origins=DemoConfig.CORS_ORIGINS,
        async_mode="threading",
        ping_timeout=10,
        ping_interval=5,
    )

    def _emit_loop():
        while not stop_emitter.is_set():
            try:
                demo_socketio.emit("telemetry_update", _snapshot())
                demo_socketio.emit("camera_status_update", demo_camera.get_status())
                demo_socketio.emit("camera_metrics_update", demo_detection.get_metrics())
                demo_socketio.emit("camera_detections_update", demo_detection.get_detections())
                demo_socketio.sleep(DemoConfig.TELEMETRY_INTERVAL_MS / 1000.0)
            except Exception:
                demo_socketio.sleep(1.0)

    def _ensure_emitter():
        nonlocal emitter_thread
        with emitter_lock:
            if emitter_thread is None or not emitter_thread.is_alive():
                stop_emitter.clear()
                emitter_thread = demo_socketio.start_background_task(_emit_loop)

    @demo_socketio.on("connect")
    def on_connect(auth=None):
        token = ""
        if isinstance(auth, dict):
            token = str(auth.get("token", "")).strip()
        if not token:
            token = request.args.get("token", "").strip()
        if not is_token_valid(token):
            return False

        emit("connection_status", {
            "status": "connected",
            "demo_mode": True,
            "read_only": True,
            "simulation_mode": True,
            "message": "Connected to Online Demonstration Service (Simulation Only)",
        })
        emit("camera_status_update", demo_camera.get_status())
        emit("camera_metrics_update", demo_detection.get_metrics())
        emit("camera_detections_update", demo_detection.get_detections())
        emit("telemetry_update", _snapshot())
        _ensure_emitter()

    @demo_socketio.on("cmd_car_move")
    def on_car_move(data):
        if isinstance(data, dict) and validate_car_command(data)[0]:
            emit("car_state_update", demo_sim.move_car(data.get("direction", "stop"), data.get("speed", 150)), broadcast=True)

    @demo_socketio.on("cmd_joystick")
    def on_joystick(data):
        if isinstance(data, dict) and validate_joystick_command(data)[0]:
            emit("car_state_update", demo_sim.move_joystick(float(data.get("x", 0.0)), float(data.get("y", 0.0))), broadcast=True)

    @demo_socketio.on("cmd_arm_move")
    def on_arm_move(data):
        if isinstance(data, dict) and validate_arm_command(data)[0]:
            emit("arm_state_update", demo_sim.move_arm(
                base=data.get("base"),
                shoulder=data.get("shoulder"),
                elbow=data.get("elbow"),
                gripper=data.get("gripper"),
            ), broadcast=True)

    @demo_socketio.on("cmd_emergency_stop")
    def on_estop():
        emit("car_state_update", demo_sim.emergency_stop(), broadcast=True)
        emit("emergency_stop_alert", {"active": True, "demo_mode": True}, broadcast=True)

    @demo_socketio.on("cmd_reset_emergency")
    def on_reset_estop():
        emit("car_state_update", demo_sim.reset_emergency_stop(), broadcast=True)
        emit("emergency_stop_alert", {"active": False, "demo_mode": True}, broadcast=True)

    if start_workers:
        demo_camera.start()
        demo_detection.start()
    elif load_yolo:
        demo_detection.load_model()

    def _cleanup():
        stop_emitter.set()
        demo_detection.shutdown()
        demo_camera.shutdown()

    atexit.register(_cleanup)
    return app


if __name__ == "__main__":
    if DemoConfig.DEMO_AUTH_ENABLED and not DemoConfig.DEMO_AUTH_TOKEN:
        raise RuntimeError("DEMO_AUTH_TOKEN must be set in demo_backend/.env when DEMO_AUTH_ENABLED=true")
    demo_app = create_demo_app(start_workers=True, load_yolo=True)
    demo_socketio.run(
        demo_app,
        host=DemoConfig.HOST,
        port=DemoConfig.PORT,
        debug=DemoConfig.DEBUG,
        allow_unsafe_werkzeug=True,
    )
