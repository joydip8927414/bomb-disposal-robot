from urllib.parse import urlparse

VALID_DIRECTIONS = (
    "forward",
    "backward",
    "left",
    "right",
    "forward_left",
    "forward_right",
    "backward_left",
    "backward_right",
    "rotate_left",
    "rotate_right",
    "stop",
)


def validate_car_command(data):
    if not isinstance(data, dict):
        return False, "Payload must be a JSON object"

    direction = data.get("direction")
    if direction not in VALID_DIRECTIONS:
        return False, f"Invalid direction '{direction}'. Must be one of {list(VALID_DIRECTIONS)}"

    speed = data.get("speed", 150)
    if isinstance(speed, bool) or not isinstance(speed, (int, float)) or speed < 0 or speed > 255:
        return False, "Speed must be a number between 0 and 255"

    return True, None


def validate_arm_command(data):
    if not isinstance(data, dict):
        return False, "Payload must be a JSON object"

    limits = {
        "base": (0, 180),
        "shoulder": (0, 180),
        "elbow": (0, 180),
        "gripper": (0, 90),
    }
    provided = False
    for joint, (lo, hi) in limits.items():
        if joint in data and data[joint] is not None:
            provided = True
            val = data[joint]
            if isinstance(val, bool) or not isinstance(val, (int, float)) or val < lo or val > hi:
                return False, f"Joint '{joint}' value must be between {lo} and {hi}"

    if not provided:
        return False, "At least one joint ('base', 'shoulder', 'elbow', 'gripper') must be provided"

    return True, None


def validate_joystick_command(data):
    if not isinstance(data, dict):
        return False, "Payload must be a JSON object"

    x = data.get("x", 0.0)
    y = data.get("y", 0.0)
    if isinstance(x, bool) or not isinstance(x, (int, float)) or abs(x) > 1.05:
        return False, "Joystick 'x' must be between -1.0 and 1.0"
    if isinstance(y, bool) or not isinstance(y, (int, float)) or abs(y) > 1.05:
        return False, "Joystick 'y' must be between -1.0 and 1.0"

    return True, None


def validate_camera_settings(data):
    if not isinstance(data, dict):
        return False, "Payload must be a JSON object"

    if "stream_url" in data:
        url = str(data["stream_url"]).strip()
        if url:
            parsed = urlparse(url)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                return False, "stream_url must be a valid http:// or https:// URL"

    if "confidence" in data:
        conf = data["confidence"]
        if isinstance(conf, bool) or not isinstance(conf, (int, float)) or conf < 0.05 or conf > 0.95:
            return False, "confidence must be a number between 0.05 and 0.95"

    if "inference_size" in data:
        size = data["inference_size"]
        if isinstance(size, bool) or not isinstance(size, int) or size not in (160, 224, 320, 416, 480, 640):
            return False, "inference_size must be one of 160, 224, 320, 416, 480, 640"

    if "model_mode" in data:
        if data["model_mode"] not in ("pretrained", "custom", "combined"):
            return False, "model_mode must be 'pretrained', 'custom', or 'combined'"

    if "jpeg_quality" in data:
        q = data["jpeg_quality"]
        if isinstance(q, bool) or not isinstance(q, int) or q < 20 or q > 95:
            return False, "jpeg_quality must be an integer between 20 and 95"

    if "resolution" in data:
        if data["resolution"] not in ("QVGA", "VGA", "SVGA"):
            return False, "resolution must be one of 'QVGA', 'VGA', 'SVGA'"

    if "device" in data:
        if str(data["device"]).lower() not in ("cpu", "cuda"):
            return False, "device must be 'cpu' or 'cuda'"

    if "auto_reconnect" in data and not isinstance(data["auto_reconnect"], bool):
        return False, "auto_reconnect must be a boolean"

    if "camera_enabled" in data and not isinstance(data["camera_enabled"], bool):
        return False, "camera_enabled must be a boolean"

    return True, None
