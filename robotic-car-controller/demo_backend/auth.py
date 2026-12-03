import hmac
from functools import wraps
from flask import jsonify, request
from config import DemoConfig


def extract_request_token() -> str:
    """Extracts bearer/header/query token from an incoming HTTP request."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip()

    header_token = request.headers.get("X-Demo-Token", "").strip()
    if header_token:
        return header_token

    return request.args.get("token", "").strip()


def is_token_valid(candidate: str) -> bool:
    """Constant-time token verification against DemoConfig.DEMO_AUTH_TOKEN."""
    if not DemoConfig.DEMO_AUTH_ENABLED:
        return True
    expected = DemoConfig.DEMO_AUTH_TOKEN
    if not expected:
        return False
    return hmac.compare_digest(candidate or "", expected)


def require_demo_auth(fn):
    """Protects demo endpoints with token authentication while letting CORS preflights pass."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if request.method == "OPTIONS":
            return ("", 204)
        if not is_token_valid(extract_request_token()):
            return (
                jsonify({
                    "success": False,
                    "code": "UNAUTHORIZED",
                    "error": "Authentication required for online demonstration service.",
                    "demo_mode": True,
                }),
                401,
            )
        return fn(*args, **kwargs)

    return wrapper
