from flask import jsonify
from werkzeug.exceptions import HTTPException
from utils.logger import logger


class APIError(Exception):
    """Base application exception for standardized JSON error responses."""

    def __init__(self, message: str, status_code: int = 400, code: str = "API_ERROR", details=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details

    def to_dict(self):
        payload = {
            "success": False,
            "error": self.message,
            "code": self.code,
        }
        if self.details is not None:
            payload["details"] = self.details
        return payload


class ValidationError(APIError):
    def __init__(self, message: str, details=None):
        super().__init__(message, status_code=400, code="VALIDATION_ERROR", details=details)


class ResourceNotFoundError(APIError):
    def __init__(self, message: str = "Requested resource was not found"):
        super().__init__(message, status_code=404, code="NOT_FOUND")


class CameraUnavailableError(APIError):
    def __init__(self, message: str = "Camera stream is currently unavailable"):
        super().__init__(message, status_code=503, code="CAMERA_UNAVAILABLE")


class SimulationLockedError(APIError):
    def __init__(self, message: str = "Simulation emergency stop is active"):
        super().__init__(message, status_code=409, code="EMERGENCY_STOP_ACTIVE")


def register_error_handlers(app):
    """Registers centralized JSON error handlers on the Flask app."""

    @app.errorhandler(APIError)
    def handle_api_error(err: APIError):
        logger.warning(f"APIError [{err.code}]: {err.message}")
        return jsonify(err.to_dict()), err.status_code

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        return jsonify({
            "success": False,
            "error": err.description or err.name,
            "code": f"HTTP_{err.code}",
        }), err.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        logger.exception(f"Unhandled exception: {err}")
        return jsonify({
            "success": False,
            "error": "Internal server error",
            "code": "INTERNAL_SERVER_ERROR",
        }), 500
