from flask import Blueprint, jsonify, request
from services.db_service import add_log, clear_logs, get_logs
from utils.exceptions import ValidationError

logs_bp = Blueprint("logs", __name__, url_prefix="/api/logs")


@logs_bp.route("", methods=["GET"])
def fetch_logs():
    raw_limit = request.args.get("limit", "100")
    try:
        limit = int(raw_limit)
    except ValueError as exc:
        raise ValidationError("Query parameter 'limit' must be an integer") from exc

    if limit < 1 or limit > 500:
        raise ValidationError("Query parameter 'limit' must be between 1 and 500")

    level = request.args.get("level")
    category = request.args.get("category")
    logs = get_logs(limit=limit, level=level, category=category)
    return jsonify({"success": True, "count": len(logs), "logs": logs}), 200


@logs_bp.route("", methods=["POST"])
def create_log():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError("Payload must be a JSON object")

    level = str(data.get("level", "INFO")).upper()
    if level not in ("DEBUG", "INFO", "WARNING", "ERROR"):
        raise ValidationError("Log level must be one of DEBUG, INFO, WARNING, ERROR")

    category = str(data.get("category", "SYSTEM")).upper()
    message = str(data.get("message", "")).strip()
    if not message:
        raise ValidationError("Message is required")

    log_id = add_log(level, category, message, data.get("details"))
    return jsonify({"success": True, "id": log_id}), 201


@logs_bp.route("", methods=["DELETE"])
def remove_logs():
    cleared = clear_logs()
    add_log("INFO", "SYSTEM", "Activity logs cleared by operator")
    return jsonify({"success": cleared, "message": "Logs cleared successfully"}), 200
