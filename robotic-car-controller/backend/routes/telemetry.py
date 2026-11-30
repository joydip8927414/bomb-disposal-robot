from flask import Blueprint, jsonify
from services.telemetry_service import telemetry_service

telemetry_bp = Blueprint("telemetry", __name__, url_prefix="/api/telemetry")


@telemetry_bp.route("", methods=["GET"])
def get_telemetry():
    snapshot = telemetry_service.get_current_snapshot()
    return jsonify({"success": True, "telemetry": snapshot}), 200


@telemetry_bp.route("/current", methods=["GET"])
def get_current_telemetry():
    snapshot = telemetry_service.get_current_snapshot()
    return jsonify({"success": True, "telemetry": snapshot}), 200


@telemetry_bp.route("/history", methods=["GET"])
def get_telemetry_history():
    history = telemetry_service.get_history()
    return jsonify({"success": True, "history": history}), 200
