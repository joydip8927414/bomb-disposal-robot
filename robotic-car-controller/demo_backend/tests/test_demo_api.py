import os
import sys
import time
import cv2
import numpy as np
import pytest

DEMO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if DEMO_DIR not in sys.path:
    sys.path.insert(0, DEMO_DIR)

from app import create_demo_app, demo_socketio
from config import DemoConfig, build_demo_cors_origins
from demo_camera import demo_camera
from demo_detection import demo_detection
from demo_simulation import demo_sim


@pytest.fixture(scope="module")
def demo_app_instance():
    DemoConfig.DEMO_AUTH_ENABLED = True
    DemoConfig.DEMO_AUTH_TOKEN = "ephemeral-pytest-demo-token"
    app = create_demo_app(start_workers=False, load_yolo=True)
    app.config["TESTING"] = True
    return app


@pytest.fixture()
def client(demo_app_instance):
    demo_sim.reset_all()
    return demo_app_instance.test_client()


def _auth_headers():
    return {"Authorization": "Bearer ephemeral-pytest-demo-token"}


def test_demo_requires_authentication_and_accepts_valid_token(demo_app_instance, client):
    # Unauthenticated REST calls must fail with 401
    assert client.get("/api/health").status_code == 401
    assert client.get("/api/camera/status").status_code == 401
    assert client.get("/api/telemetry").status_code == 401
    assert client.post("/api/simulation/control", json={"type": "car", "direction": "forward"}).status_code == 401

    # Valid Bearer token succeeds
    res = client.get("/api/health", headers=_auth_headers())
    assert res.status_code == 200
    data = res.get_json()
    assert data["demo_mode"] is True
    assert data["read_only"] is True
    assert data["simulation_mode"] is True
    assert data["model_loaded"] is True

    # Socket.IO rejects unauthenticated connections and accepts valid auth payload
    bad_sio = demo_socketio.test_client(demo_app_instance)
    assert not bad_sio.is_connected()

    ok_sio = demo_socketio.test_client(
        demo_app_instance,
        auth={"token": "ephemeral-pytest-demo-token"},
    )
    assert ok_sio.is_connected()
    ok_sio.disconnect()


def test_demo_strict_cors_allowlist_without_wildcard(client):
    origins = build_demo_cors_origins()
    assert "https://bomb-disposal-robot.joydip8927414.workers.dev" in origins
    assert "http://localhost:5173" in origins
    assert "*" not in origins

    allowed_cf = client.get(
        "/api/health",
        headers={**_auth_headers(), "Origin": "https://bomb-disposal-robot.joydip8927414.workers.dev"},
    )
    assert (
        allowed_cf.headers.get("Access-Control-Allow-Origin")
        == "https://bomb-disposal-robot.joydip8927414.workers.dev"
    )

    blocked = client.get(
        "/api/health",
        headers={**_auth_headers(), "Origin": "https://untrusted-site.example"},
    )
    assert blocked.headers.get("Access-Control-Allow-Origin") is None


def test_demo_is_readonly_and_simulation_only(client):
    # Persistent camera settings / URL injection / log mutations are blocked with 403
    assert client.post("/api/camera/settings", headers=_auth_headers(), json={"stream_url": "http://10.0.0.1/stream"}).status_code == 403
    assert client.post("/api/camera/model-mode", headers=_auth_headers(), json={"model_mode": "custom"}).status_code == 403
    assert client.post("/api/logs", headers=_auth_headers(), json={"message": "x"}).status_code == 403
    assert client.delete("/api/logs", headers=_auth_headers()).status_code == 403

    # Simulation-only controls work purely in memory
    car_res = client.post(
        "/api/simulation/control",
        headers=_auth_headers(),
        json={"type": "car", "direction": "forward", "speed": 150},
    )
    assert car_res.status_code == 200
    assert car_res.get_json()["state"]["direction"] == "forward"


def test_demo_prerecorded_stream_and_yolo26_inference(client):
    demo_camera.enable()
    deadline = time.time() + 4.0
    while time.time() < deadline and not demo_camera.is_connected:
        time.sleep(0.05)

    assert demo_camera.is_connected is True
    frame, seq = demo_camera.get_latest_frame()
    assert frame is not None
    annotated, detections = demo_detection.run_inference_on_frame(frame, seq=seq)
    assert annotated.shape == frame.shape
    assert len(detections) >= 1

    raw_chunk = next(demo_camera.generate_raw_mjpeg_stream())
    proc_chunk = next(demo_detection.generate_processed_mjpeg_stream())
    for chunk in (raw_chunk, proc_chunk):
        s = chunk.find(b"\xff\xd8")
        e = chunk.find(b"\xff\xd9", s + 2)
        img = cv2.imdecode(np.frombuffer(chunk[s : e + 2], np.uint8), cv2.IMREAD_COLOR)
        assert img.shape == frame.shape

    demo_camera.shutdown()
