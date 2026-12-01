from http.server import BaseHTTPRequestHandler, HTTPServer
import os
from pathlib import Path
import sys
import threading
import time
import cv2
import numpy as np
import pytest
import ultralytics

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, socketio
from config import build_cors_origins
from services.camera_service import camera_service
from services.custom_prop_service import custom_prop_service
from services.detection_service import (
    detection_service,
    get_class_color_hex,
    hex_to_bgr,
)
from services.simulation_service import simulation_service


class _MockMJPEGHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/stream":
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
        self.end_headers()

        img = np.full((240, 320, 3), 240, dtype=np.uint8)
        cv2.rectangle(img, (40, 40), (200, 180), (60, 120, 200), -1)
        ok, jpg = cv2.imencode(".jpg", img)
        frame_bytes = jpg.tobytes() if ok else b""

        try:
            for _ in range(15):
                self.wfile.write(b"--frame\r\n")
                self.wfile.write(b"Content-Type: image/jpeg\r\n\r\n")
                self.wfile.write(frame_bytes + b"\r\n")
                self.wfile.flush()
                time.sleep(0.05)
        except OSError:
            pass

    def log_message(self, format, *args):
        return


@pytest.fixture(scope="module")
def app_instance():
    app = create_app(start_workers=False, load_yolo=True)
    app.config["TESTING"] = True
    return app


@pytest.fixture()
def client(app_instance):
    simulation_service.reset_all()
    return app_instance.test_client()


def test_health_and_yolo26_80_classes_loaded(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["model_loaded"] is True
    assert data["model_name"] == "yolo26n.pt"

    met_res = client.get("/api/camera/metrics")
    assert met_res.status_code == 200
    met = met_res.get_json()
    assert met["total_supported_classes"] == 80


def test_exact_class_color_mappings():
    assert get_class_color_hex("person", 0) == "#2563EB"
    assert get_class_color_hex("bottle", 39) == "#16A34A"
    assert get_class_color_hex("cell phone", 67) == "#9333EA"
    assert get_class_color_hex("laptop", 63) == "#0891B2"
    assert get_class_color_hex("chair", 56) == "#EA580C"
    assert get_class_color_hex("backpack", 24) == "#CA8A04"
    assert get_class_color_hex("car", 2) == "#DB2777"
    assert get_class_color_hex("marked demonstration prop", 0) == "#EF4444"
    # Verify hex -> BGR matches OpenCV ordering
    assert hex_to_bgr("#2563EB") == (235, 99, 37)
    assert hex_to_bgr("#EF4444") == (68, 68, 239)


def test_multi_class_real_image_detection_and_summary(client):
    assets_dir = Path(ultralytics.__file__).resolve().parent / "assets"
    sample_path = assets_dir / "bus.jpg"
    assert sample_path.exists()

    img = cv2.imread(str(sample_path))
    assert img is not None
    orig_h, orig_w = img.shape[:2]

    annotated, detections = detection_service.run_inference_on_frame(img, seq=1)
    # Zero cropping or zoom: output dimensions must strictly equal original dimensions
    assert annotated.shape == (orig_h, orig_w, 3)
    assert len(detections) >= 2

    det_payload = client.get("/api/camera/detections").get_json()
    assert det_payload["count"] == len(detections)
    assert det_payload["classes_detected"] >= 2
    assert len(det_payload["class_summary"]) >= 2

    labels = {d["label"] for d in det_payload["detections"]}
    assert "Person" in labels or "Bus" in labels
    for d in det_payload["detections"]:
        assert d["color"].startswith("#") and len(d["color"]) == 7
        assert 0.0 <= d["confidence_pct"] <= 100.0


def test_custom_demo_dataset_validation_reports_missing_honestly(client):
    res = client.get("/api/camera/dataset/status")
    assert res.status_code == 200
    data = res.get_json()
    assert data["dataset_ready"] is False
    assert data["custom_model_available"] is False
    assert len(data["missing_requirements"]) >= 1

    eval_res = custom_prop_service.evaluate_model()
    assert eval_res["evaluated"] is False
    assert eval_res["metrics"] is None

    # Switching to custom mode when weights don't exist must return 400 cleanly
    bad_mode = client.post("/api/camera/model-mode", json={"model_mode": "combined"})
    assert bad_mode.status_code == 400


def test_camera_disconnected_returns_503_without_fake_frames(client):
    camera_service._set_disconnected("DISCONNECTED", "Test offline state")
    status_res = client.get("/api/camera/status")
    assert status_res.status_code == 200
    assert status_res.get_json()["connected"] is False

    assert client.get("/api/camera/stream").status_code == 503
    assert client.get("/api/camera/processed-stream").status_code == 503


def test_live_mjpeg_ingest_and_identical_raw_processed_proportions(client):
    server = HTTPServer(("127.0.0.1", 0), _MockMJPEGHandler)
    port = server.server_address[1]
    srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
    srv_thread.start()

    original_url = camera_service.stream_url
    try:
        camera_service.stream_url = f"http://127.0.0.1:{port}/stream"
        camera_service.start()
        detection_service.start()

        deadline = time.time() + 4.0
        while time.time() < deadline and not camera_service.is_connected:
            time.sleep(0.05)

        assert camera_service.is_connected is True
        raw_chunk = next(camera_service.generate_raw_mjpeg_stream())
        proc_chunk = next(detection_service.generate_processed_mjpeg_stream())

        # Extract JPEG payloads and verify identical dimensions
        def _decode_chunk(chunk):
            s = chunk.find(b"\xff\xd8")
            e = chunk.find(b"\xff\xd9", s + 2)
            arr = np.frombuffer(chunk[s : e + 2], dtype=np.uint8)
            return cv2.imdecode(arr, cv2.IMREAD_COLOR)

        raw_img = _decode_chunk(raw_chunk)
        proc_img = _decode_chunk(proc_chunk)
        assert raw_img.shape == (240, 320, 3)
        assert proc_img.shape == (240, 320, 3)
    finally:
        server.shutdown()
        server.server_close()
        camera_service.stream_url = original_url
        detection_service.shutdown()
        camera_service.shutdown()


def test_simulation_telemetry_cors_and_socketio(app_instance, client):
    t_res = client.get("/api/telemetry")
    assert t_res.status_code == 200

    sim_res = client.post("/api/simulation/control", json={"type": "car", "direction": "forward", "speed": 180})
    assert sim_res.status_code == 200

    allowed = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert allowed.headers.get("Access-Control-Allow-Origin") == "http://localhost:5173"

    sio_client = socketio.test_client(app_instance)
    assert sio_client.is_connected()
    events = [item["name"] for item in sio_client.get_received()]
    assert "camera_detections_update" in events
    assert "camera_metrics_update" in events
    sio_client.disconnect()


def test_camera_power_toggle_pauses_capture_and_inference(client):
    stop_res = client.post("/api/camera/stop")
    assert stop_res.status_code == 200
    stop_data = stop_res.get_json()
    assert stop_data["success"] is True
    assert stop_data["enabled"] is False
    assert stop_data["connected"] is False
    assert stop_data["connection_state"] == "DISABLED"

    status_res = client.get("/api/camera/status")
    assert status_res.status_code == 200
    status_data = status_res.get_json()
    assert status_data["enabled"] is False
    assert status_data["inference_active"] is False

    metrics_res = client.get("/api/camera/metrics")
    assert metrics_res.status_code == 200
    metrics_data = metrics_res.get_json()
    assert metrics_data["camera_enabled"] is False
    assert metrics_data["inference_active"] is False

    # Streams must return 503 cleanly when software capture is disabled
    assert client.get("/api/camera/stream").status_code == 503
    assert client.get("/api/camera/processed-stream").status_code == 503

    start_res = client.post("/api/camera/start")
    assert start_res.status_code == 200
    start_data = start_res.get_json()
    assert start_data["success"] is True
    assert start_data["enabled"] is True


def test_camera_settings_validation_and_reset(client):
    original_url = camera_service.stream_url
    try:
        # Invalid jpeg_quality, resolution, device, and auto_reconnect must return 400
        assert client.post("/api/camera/settings", json={"jpeg_quality": 10}).status_code == 400
        assert client.post("/api/camera/settings", json={"resolution": "4K"}).status_code == 400
        assert client.post("/api/camera/settings", json={"device": "tpu"}).status_code == 400
        assert client.post("/api/camera/settings", json={"auto_reconnect": "yes"}).status_code == 400

        # Valid settings update against unreachable local port avoids remote wait
        ok_res = client.post(
            "/api/camera/settings",
            json={
                "stream_url": "http://127.0.0.1:59999/stream",
                "confidence": 0.65,
                "inference_size": 416,
                "jpeg_quality": 85,
                "auto_reconnect": False,
                "device": "cpu",
            },
        )
        assert ok_res.status_code == 200
        ok_data = ok_res.get_json()
        assert ok_data["confidence_threshold"] == 0.65
        assert ok_data["inference_size"] == 416
        assert ok_data["jpeg_quality"] == 85
        assert ok_data["auto_reconnect"] is False
        assert ok_data["device"] == "cpu"

        # Reset restores Config defaults
        reset_res = client.post("/api/camera/settings/reset")
        assert reset_res.status_code == 200
        reset_data = reset_res.get_json()
        assert reset_data["success"] is True
        assert reset_data["auto_reconnect"] is True
        assert reset_data["target_resolution"] == "VGA"
        assert reset_data["confidence_threshold"] == 0.5
        assert reset_data["inference_size"] == 320
    finally:
        camera_service.stream_url = original_url
        camera_service.shutdown()


def test_cors_allows_cloudflare_pages_and_local_dev():
    origins = build_cors_origins(
        frontend_url="https://bomb-disposal-robot.pages.dev/",
        extra_origins="https://bomb-disposal-robot.vercel.app/, http://192.168.1.50:5173",
        origin_regex=r"^https://[a-z0-9-]+\.bomb-disposal-robot\.pages\.dev$",
    )
    assert "https://bomb-disposal-robot.pages.dev" in origins
    assert "https://bomb-disposal-robot.vercel.app" in origins
    assert "http://localhost:5173" in origins
    assert "http://127.0.0.1:5173" in origins
    assert "http://192.168.1.50:5173" in origins
    # Compiled regex pattern should match Cloudflare Pages preview deployments
    regex_items = [item for item in origins if hasattr(item, "match")]
    assert len(regex_items) == 1
    assert regex_items[0].match("https://develop.bomb-disposal-robot.pages.dev") is not None
