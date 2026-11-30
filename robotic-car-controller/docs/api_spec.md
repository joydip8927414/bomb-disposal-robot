# Robotics Command Center — REST & Socket.IO API Specification

## 1. REST Endpoints

Base URL: `http://127.0.0.1:5000/api` (or `http://localhost:5000/api`)

### Health & System Status
- **`GET /api/health`**
  - Returns backend health, uptime, `model_loaded`, `model_name` (`yolo26n.pt`), and simulation safety status.
- **`GET /api/system/status`**
  - Returns system uptime, CORS origins, camera status, YOLO26 metrics, and simulation summary.

### ESP32-CAM & YOLO26 Vision
- **`GET /api/camera/status`**
  - Returns `enabled` (`true`/`false`), `connected` (`true`/`false`), `inference_active` (`true`/`false`), `connection_state` (`DISABLED` | `CONNECTING` | `CONNECTED` | `DISCONNECTED`), `stream_url`, `target_resolution` (`QVGA` | `VGA` | `SVGA`), `jpeg_quality`, `auto_reconnect`, `last_error`, `last_frame_timestamp`, `fps`, and `resolution`.
- **`POST /api/camera/start`**
  - Enables software ESP32-CAM capture (`enabled: true`), spawns/resumes single capture thread, and resumes YOLO26 inference.
- **`POST /api/camera/stop`**
  - Disables software ESP32-CAM capture (`enabled: false`), closes active HTTP MJPEG socket, and pauses YOLO26 inference without claiming physical ESP32 hardware power-off.
- **`GET /api/camera/stream`**
  - Returns raw ESP32-CAM `multipart/x-mixed-replace` MJPEG stream (or HTTP `503` JSON error when camera is disabled or disconnected).
- **`GET /api/camera/processed-stream`**
  - Returns YOLO26n-processed `multipart/x-mixed-replace` MJPEG stream with bounding boxes, class labels, and confidence percentages (or HTTP `503` when disabled or disconnected).
- **`GET /api/camera/detections`**
  - Returns all recognized objects (80 COCO classes + optional custom demo props), `class_summary` counts, exact hex `color` per class, `simulated_demo_alerts`, `count`, `classes_detected`, `model`, and `model_mode`.
- **`GET /api/camera/metrics`**
  - Returns `camera_enabled`, `inference_active`, `cuda_available`, actual `camera_fps`, `inference_fps`, `inference_latency_ms`, `resolution`, `raw_resolution`, `processed_resolution`, `model_name`, `model_mode`, `total_supported_classes`, `model_loaded`, `custom_model_loaded`, `device`, `inference_size`, and `detected_count`.
- **`GET /api/camera/dataset/status`**
  - Validates the harmless demonstration prop dataset (`backend/datasets/demo_props/`) and reports `dataset_ready`, `splits`, `custom_model_available`, `last_evaluation`, and `missing_requirements`.
- **`POST /api/camera/model-mode`**
  - Switches detection pipeline between `pretrained` (80 COCO classes), `custom`, or `combined` (rejects `custom`/`combined` with HTTP `400` if custom model weights have not been trained).
- **`GET /api/camera/snapshot?processed=true`**
  - Single JPEG frame capture.
- **`POST /api/camera/reconnect`**
  - Triggers immediate reconnection to configured `CAMERA_URL` (or provided `stream_url`).
- **`POST /api/camera/settings`**
  - Updates `stream_url`, `resolution` (`QVGA` | `VGA` | `SVGA`), `jpeg_quality` (`20`–`95`), `auto_reconnect` (`true`/`false`), `camera_enabled` (`true`/`false`), `confidence` (`0.05`–`0.95`), `inference_size` (`160`, `224`, `320`, `416`, `480`, `640`), `device` (`cpu` | `cuda`), and `model_mode`.
- **`POST /api/camera/settings/reset`**
  - Restores backend camera and computer vision settings back to environment defaults.

### Telemetry, Simulation & Logs
- **`GET /api/telemetry`**, **`GET /api/telemetry/current`**, **`GET /api/telemetry/history`**
- **`GET /api/simulation/status`**, **`POST /api/simulation/control`**, **`POST /api/simulation/stop`**
- **`GET /api/logs`**, **`POST /api/logs`**, **`DELETE /api/logs`**

---

## 2. Socket.IO Events

### Server -> Client
- `connection_status`
- `camera_status_update`
- `camera_metrics_update`
- `camera_detections_update`
- `telemetry_update`
- `car_state_update`
- `arm_state_update`
- `emergency_stop_alert`
- `logs_update`

### Client -> Server
- `cmd_car_move`, `cmd_joystick`, `cmd_arm_move`, `cmd_emergency_stop`, `cmd_reset_emergency`
