import cv2
from flask import Blueprint, Response, jsonify, request
from config import Config
from services.camera_service import camera_service
from services.custom_prop_service import custom_prop_service
from services.db_service import add_log
from services.detection_service import detection_service
from utils.exceptions import CameraUnavailableError, ValidationError
from utils.validators import validate_camera_settings

camera_bp = Blueprint("camera", __name__, url_prefix="/api/camera")


@camera_bp.route("/status", methods=["GET"])
def camera_status():
    status = camera_service.get_status()
    return jsonify({
        "success": True,
        "inference_active": bool(status["enabled"] and status["connected"] and detection_service.model_loaded),
        **status,
    }), 200


@camera_bp.route("/start", methods=["POST"])
def start_camera():
    """Enables software camera capture and resumes YOLO26 inference."""
    status = camera_service.enable()
    add_log("INFO", "CAMERA", f"Camera stream enabled by operator ({status['stream_url']})")
    return jsonify({
        "success": True,
        "message": "Camera capture enabled. Connecting to ESP32-CAM...",
        **status,
    }), 200


@camera_bp.route("/stop", methods=["POST"])
def stop_camera():
    """Disables software camera capture, releases stream connection, and pauses YOLO26 inference."""
    status = camera_service.disable()
    add_log("INFO", "CAMERA", "Camera stream disabled by operator; YOLO inference paused.")
    return jsonify({
        "success": True,
        "message": "Camera capture and inference stopped.",
        **status,
    }), 200


@camera_bp.route("/stream", methods=["GET"])
def raw_video_stream():
    """Returns the raw ESP32-CAM MJPEG stream or 503 if disabled/disconnected."""
    if not camera_service.enabled:
        raise CameraUnavailableError("Camera capture is disabled (OFF)")
    if not camera_service.is_connected:
        raise CameraUnavailableError(
            camera_service.last_error or "ESP32-CAM stream is currently disconnected"
        )
    return Response(
        camera_service.generate_raw_mjpeg_stream(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )


@camera_bp.route("/processed-stream", methods=["GET"])
def processed_video_stream():
    """Returns the YOLO26n-processed MJPEG stream with color-coded bounding boxes and labels."""
    if not camera_service.enabled:
        raise CameraUnavailableError("Camera capture is disabled (OFF)")
    if not camera_service.is_connected:
        raise CameraUnavailableError(
            camera_service.last_error or "ESP32-CAM stream is currently disconnected"
        )
    return Response(
        detection_service.generate_processed_mjpeg_stream(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )


@camera_bp.route("/detections", methods=["GET"])
def camera_detections():
    """Returns recognized objects, class-wise counts, color mappings, and simulated demo alerts."""
    payload = detection_service.get_detections()
    return jsonify({
        "success": True,
        "camera_enabled": camera_service.enabled,
        "camera_connected": camera_service.is_connected,
        **payload,
    }), 200


@camera_bp.route("/metrics", methods=["GET"])
def camera_metrics():
    """Returns actual camera FPS, inference FPS, latency, resolution, and active model info."""
    metrics = detection_service.get_metrics()
    return jsonify({"success": True, **metrics}), 200


@camera_bp.route("/dataset/status", methods=["GET"])
def demo_dataset_status():
    """Returns validation status of the custom harmless prop dataset and custom model availability."""
    return jsonify({"success": True, **custom_prop_service.get_status()}), 200


@camera_bp.route("/model-mode", methods=["POST"])
def set_model_mode():
    data = request.get_json(silent=True) or {}
    mode = data.get("model_mode")
    if mode not in ("pretrained", "custom", "combined"):
        raise ValidationError("model_mode must be 'pretrained', 'custom', or 'combined'")

    if mode in ("custom", "combined") and not custom_prop_service.model_loaded:
        if not custom_prop_service.load_model():
            raise ValidationError(
                custom_prop_service.model_error
                or "Custom demonstration model is not trained/available yet. Dataset required."
            )

    detection_service.configure(model_mode=mode)
    add_log("INFO", "VISION", f"Detection model mode switched to '{mode}'")
    return jsonify({
        "success": True,
        "model_mode": detection_service.model_mode,
        "custom_model_loaded": custom_prop_service.model_loaded,
    }), 200


@camera_bp.route("/snapshot", methods=["GET"])
def video_snapshot():
    processed = request.args.get("processed", "true").lower() != "false"
    if not camera_service.enabled or not camera_service.is_connected:
        raise CameraUnavailableError("Cannot capture snapshot while ESP32-CAM is disabled or disconnected")

    if processed:
        frame, _ = detection_service.get_latest_annotated_frame()
        if frame is None:
            frame, _ = camera_service.get_latest_frame()
    else:
        frame, _ = camera_service.get_latest_frame()

    if frame is None:
        raise CameraUnavailableError("No live frame available for snapshot")

    ret, jpeg = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    if not ret:
        raise CameraUnavailableError("Failed to encode snapshot frame")
    return Response(jpeg.tobytes(), mimetype="image/jpeg")


@camera_bp.route("/reconnect", methods=["POST"])
def reconnect_camera():
    data = request.get_json(silent=True) or {}
    new_url = data.get("stream_url")
    if new_url is not None:
        valid, err = validate_camera_settings({"stream_url": new_url})
        if not valid:
            raise ValidationError(err)
    status = camera_service.reconnect(new_url=new_url)
    add_log("INFO", "CAMERA", f"Manual camera reconnect requested ({camera_service.stream_url})")
    return jsonify({"success": True, **status}), 200


@camera_bp.route("/settings", methods=["POST"])
def camera_settings():
    data = request.get_json(silent=True)
    if data is None:
        raise ValidationError("Invalid or missing JSON payload")

    valid, err = validate_camera_settings(data)
    if not valid:
        raise ValidationError(err)

    if "model_mode" in data:
        mode = data["model_mode"]
        if mode in ("custom", "combined") and not custom_prop_service.model_loaded:
            if not custom_prop_service.load_model():
                raise ValidationError(
                    custom_prop_service.model_error
                    or "Custom demonstration model is not available yet."
                )

    detection_service.configure(
        confidence=data.get("confidence"),
        inference_size=data.get("inference_size"),
        model_mode=data.get("model_mode"),
        device=data.get("device"),
    )

    hw_result = camera_service.configure(
        jpeg_quality=data.get("jpeg_quality"),
        auto_reconnect=data.get("auto_reconnect"),
        resolution=data.get("resolution"),
    )

    if "camera_enabled" in data:
        if data["camera_enabled"]:
            camera_service.enable()
        else:
            camera_service.disable()

    if "stream_url" in data:
        new_url = str(data["stream_url"]).strip()
        if new_url != camera_service.stream_url:
            camera_service.reconnect(new_url=new_url)
            add_log("INFO", "CAMERA", f"Camera stream URL updated to {new_url}")

    return jsonify({
        "success": True,
        "stream_url": camera_service.stream_url,
        "camera_enabled": camera_service.enabled,
        "target_resolution": camera_service.target_resolution,
        "jpeg_quality": camera_service.jpeg_quality,
        "auto_reconnect": camera_service.auto_reconnect,
        "confidence_threshold": detection_service.confidence,
        "inference_size": detection_service.inference_size,
        "device": detection_service.device,
        "model_name": detection_service.model_name,
        "model_mode": detection_service.model_mode,
        "hardware_config_result": hw_result,
    }), 200


@camera_bp.route("/settings/reset", methods=["POST"])
def reset_camera_settings():
    """Restores camera and computer vision settings back to environment defaults."""
    detection_service.configure(
        confidence=Config.DETECTION_CONFIDENCE,
        inference_size=Config.INFERENCE_SIZE,
        model_mode="pretrained",
        device=Config.DEVICE,
    )
    camera_service.configure(
        jpeg_quality=Config.JPEG_QUALITY,
        auto_reconnect=True,
        resolution="VGA",
    )
    if camera_service.stream_url != Config.CAMERA_URL:
        camera_service.reconnect(new_url=Config.CAMERA_URL)
    elif not camera_service.enabled:
        camera_service.enable()

    add_log("INFO", "SYSTEM", "Camera and vision settings reset to defaults")
    return jsonify({
        "success": True,
        "stream_url": camera_service.stream_url,
        "camera_enabled": camera_service.enabled,
        "target_resolution": camera_service.target_resolution,
        "jpeg_quality": camera_service.jpeg_quality,
        "auto_reconnect": camera_service.auto_reconnect,
        "confidence_threshold": detection_service.confidence,
        "inference_size": detection_service.inference_size,
        "device": detection_service.device,
        "model_mode": detection_service.model_mode,
    }), 200
