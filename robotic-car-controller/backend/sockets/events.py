import threading
from flask_socketio import emit
from config import Config
from services.camera_service import camera_service
from services.db_service import add_log, get_logs
from services.detection_service import detection_service
from services.simulation_service import simulation_service
from services.telemetry_service import telemetry_service
from utils.logger import logger
from utils.validators import (
    validate_arm_command,
    validate_car_command,
    validate_joystick_command,
)

_telemetry_thread = None
_thread_lock = threading.Lock()
_stop_telemetry = threading.Event()


def register_socket_events(socketio):
    """Registers Socket.IO handlers and broadcasts real camera/YOLO26/telemetry updates."""

    def telemetry_emitter():
        logger.info("Started Socket.IO real-time broadcaster.")
        last_log_id = None
        while not _stop_telemetry.is_set():
            try:
                socketio.emit("telemetry_update", telemetry_service.get_current_snapshot())
                socketio.emit("camera_status_update", camera_service.get_status())
                socketio.emit("camera_metrics_update", detection_service.get_metrics())
                socketio.emit("camera_detections_update", detection_service.get_detections())

                latest_logs = get_logs(limit=15)
                if latest_logs:
                    newest_id = latest_logs[0]["id"]
                    if newest_id != last_log_id:
                        last_log_id = newest_id
                        socketio.emit("logs_update", {"logs": latest_logs})

                socketio.sleep(Config.TELEMETRY_INTERVAL_MS / 1000.0)
            except Exception as exc:
                logger.error(f"Error in telemetry emitter: {exc}")
                socketio.sleep(1.0)

    def start_broadcaster():
        global _telemetry_thread
        with _thread_lock:
            if _telemetry_thread is None or not _telemetry_thread.is_alive():
                _stop_telemetry.clear()
                _telemetry_thread = socketio.start_background_task(telemetry_emitter)

    @socketio.on("connect")
    def handle_connect():
        logger.info("Client connected via Socket.IO")
        add_log("INFO", "NETWORK", "Dashboard client connected via Socket.IO")
        emit(
            "connection_status",
            {
                "status": "connected",
                "simulation_mode": Config.SIMULATION_MODE,
                "message": "Connected to Robotics Command Center Backend",
            },
        )
        emit("camera_status_update", camera_service.get_status())
        emit("camera_metrics_update", detection_service.get_metrics())
        emit("camera_detections_update", detection_service.get_detections())
        emit("telemetry_update", telemetry_service.get_current_snapshot())
        start_broadcaster()

    @socketio.on("disconnect")
    def handle_disconnect():
        logger.info("Client disconnected from Socket.IO")
        add_log("INFO", "NETWORK", "Dashboard client disconnected")

    @socketio.on("cmd_car_move")
    def handle_cmd_car_move(data):
        if not isinstance(data, dict):
            emit("error_event", {"error": "Invalid car command payload"})
            return
        valid, err = validate_car_command(data)
        if not valid:
            emit("error_event", {"error": err})
            return
        state = simulation_service.move_car(data.get("direction", "stop"), data.get("speed", 150))
        emit("car_state_update", state, broadcast=True)

    @socketio.on("cmd_joystick")
    def handle_cmd_joystick(data):
        if not isinstance(data, dict):
            emit("error_event", {"error": "Invalid joystick payload"})
            return
        valid, err = validate_joystick_command(data)
        if not valid:
            emit("error_event", {"error": err})
            return
        state = simulation_service.move_joystick(float(data.get("x", 0.0)), float(data.get("y", 0.0)))
        emit("car_state_update", state, broadcast=True)

    @socketio.on("cmd_arm_move")
    def handle_cmd_arm_move(data):
        if not isinstance(data, dict):
            emit("error_event", {"error": "Invalid arm command payload"})
            return
        valid, err = validate_arm_command(data)
        if not valid:
            emit("error_event", {"error": err})
            return
        state = simulation_service.move_arm(
            base=data.get("base"),
            shoulder=data.get("shoulder"),
            elbow=data.get("elbow"),
            gripper=data.get("gripper"),
        )
        emit("arm_state_update", state, broadcast=True)

    @socketio.on("cmd_emergency_stop")
    def handle_cmd_emergency_stop():
        car_state = simulation_service.emergency_stop()
        emit("emergency_stop_alert", {"active": True, "car_state": car_state}, broadcast=True)

    @socketio.on("cmd_reset_emergency")
    def handle_cmd_reset_emergency():
        car_state = simulation_service.reset_emergency_stop()
        emit("emergency_stop_alert", {"active": False, "car_state": car_state}, broadcast=True)

    return _stop_telemetry
