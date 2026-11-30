import time
from flask import Blueprint, jsonify
from config import Config
from services.camera_service import camera_service
from services.detection_service import detection_service
from services.simulation_service import simulation_service

health_bp = Blueprint("health", __name__, url_prefix="/api")
_server_start_time = time.time()


@health_bp.route("/health", methods=["GET"])
def health_check():
    uptime_sec = round(time.time() - _server_start_time, 1)
    return jsonify({
        "success": True,
        "status": "healthy",
        "service": "Robotic Car & Manipulator Controller API",
        "version": "2.1.0",
        "uptime_seconds": uptime_sec,
        "simulation_mode": Config.SIMULATION_MODE,
        "model_loaded": detection_service.model_loaded,
        "model_name": detection_service.model_name,
        "safety": {
            "physical_actuators_connected": False,
            "simulation_only": True,
            "target_use": "Ordinary Harmless Classroom Objects Only",
        },
    }), 200


@health_bp.route("/system/status", methods=["GET"])
def system_status():
    uptime_sec = round(time.time() - _server_start_time, 1)
    cam = camera_service.get_status()
    det = detection_service.get_metrics()
    sim = simulation_service.get_status()

    return jsonify({
        "success": True,
        "system": {
            "status": "online",
            "uptime_seconds": uptime_sec,
            "simulation_mode": Config.SIMULATION_MODE,
            "physical_actuators_connected": False,
            "cors_origins": Config.CORS_ORIGINS,
            "log_level": Config.LOG_LEVEL,
        },
        "camera": cam,
        "detection": det,
        "simulation": {
            "emergency_stop": sim["car"]["emergency_stop"],
            "car_direction": sim["car"]["direction"],
            "car_speed": sim["car"]["speed"],
            "arm_joints": sim["arm"]["joints"],
        },
    }), 200
