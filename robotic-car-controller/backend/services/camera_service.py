from datetime import datetime, timezone
import threading
import time
from urllib.parse import urlparse
import cv2
import numpy as np
import requests
from config import Config
from utils.logger import logger

ESP32_FRAMESIZE_MAP = {
    "QVGA": 5,   # 320x240
    "VGA": 8,    # 640x480
    "SVGA": 9,   # 800x600
}


class CameraService:
    """
    Thread-safe ESP32-CAM MJPEG capture service using OpenCV.
    - Supports software ON/OFF lifecycle (stops HTTP capture & releases resources cleanly)
    - Single shared camera connection in a single background thread
    - Latest-frame-only storage (zero queue buffering / low latency)
    - Configurable automatic reconnection, JPEG quality, and hardware resolution requests
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._state_event = threading.Event()
        self._worker_thread = None
        self._active_response = None

        self.enabled = True
        self.auto_reconnect = True
        self.stream_url = Config.CAMERA_URL
        self.jpeg_quality = Config.JPEG_QUALITY
        self.target_resolution = "VGA"  # QVGA | VGA | SVGA

        self.is_connected = False
        self.connection_state = "CONNECTING"
        self._has_attempted = False
        self.last_error = None
        self.last_frame_timestamp = None
        self.last_frame_epoch = None

        self.fps = 0.0
        self.resolution = None
        self._frame_count = 0
        self._last_fps_ts = time.time()

        self._latest_frame = None
        self._frame_seq = 0

    def start(self):
        """Starts the single background camera capture worker if not already running."""
        with self._lock:
            if self._worker_thread is not None and self._worker_thread.is_alive():
                return
            self._stop_event.clear()
            self._worker_thread = threading.Thread(
                target=self._capture_loop, name="ESP32CamCapture", daemon=True
            )
            self._worker_thread.start()
            logger.info(f"CameraService worker started (enabled={self.enabled}, url={self.stream_url})")

    def shutdown(self):
        """Gracefully terminates worker thread and closes any active stream socket."""
        was_running = self._worker_thread is not None and self._worker_thread.is_alive()
        self._stop_event.set()
        self._state_event.set()
        self._close_active_response()
        if was_running:
            self._worker_thread.join(timeout=2.5)
            try:
                logger.info("CameraService worker stopped cleanly.")
            except ValueError:
                pass

    def enable(self):
        """Turns software camera capture ON and reconnects without creating duplicate threads."""
        with self._lock:
            self.enabled = True
            self.last_error = None
            self._has_attempted = False
            if not self.is_connected:
                self.connection_state = "CONNECTING"
        self.start()
        self._state_event.set()
        logger.info(f"Camera capture enabled (target URL: {self.stream_url})")
        return self.get_status()

    def disable(self):
        """Turns software camera capture OFF, closes HTTP connection, and frees frame buffer."""
        with self._lock:
            self.enabled = False
            self.is_connected = False
            self.connection_state = "DISABLED"
            self.last_error = None
            self.fps = 0.0
            self._latest_frame = None
        self._state_event.set()
        self._close_active_response()
        logger.info("Camera capture disabled by operator; stream connection released.")
        return self.get_status()

    def reconnect(self, new_url: str = None):
        with self._lock:
            if new_url is not None:
                self.stream_url = new_url.strip()
            self.enabled = True
            self.is_connected = False
            self._has_attempted = False
            self.connection_state = "CONNECTING"
            self.last_error = None
            self.fps = 0.0
            self._latest_frame = None
        self.start()
        self._state_event.set()
        self._close_active_response()
        logger.info(f"CameraService reconnect triggered (URL: {self.stream_url})")
        return self.get_status()

    def configure(self, jpeg_quality=None, auto_reconnect=None, resolution=None):
        hw_result = None
        with self._lock:
            if jpeg_quality is not None:
                self.jpeg_quality = max(20, min(95, int(jpeg_quality)))
            if auto_reconnect is not None:
                self.auto_reconnect = bool(auto_reconnect)
            if resolution in ESP32_FRAMESIZE_MAP:
                self.target_resolution = resolution

        if resolution in ESP32_FRAMESIZE_MAP or jpeg_quality is not None:
            hw_result = self.apply_hardware_config(
                resolution_key=resolution,
                jpeg_quality=jpeg_quality,
            )
        return hw_result

    def apply_hardware_config(self, resolution_key: str = None, jpeg_quality: int = None) -> dict:
        """
        Sends standard ESP32-CAM /control requests when supported by hardware firmware.
        Never blocks APIs long; returns honest hardware_applied status.
        """
        url = self.stream_url
        if not url:
            return {"hardware_applied": False, "detail": "No camera URL configured"}

        parsed = urlparse(url)
        host = parsed.hostname
        if not host:
            return {"hardware_applied": False, "detail": "Invalid camera host"}

        control_base = f"{parsed.scheme}://{host}/control"
        applied = []
        errors = []

        if resolution_key in ESP32_FRAMESIZE_MAP:
            fs_val = ESP32_FRAMESIZE_MAP[resolution_key]
            try:
                resp = requests.get(
                    control_base,
                    params={"var": "framesize", "val": fs_val},
                    timeout=2.0,
                )
                if resp.status_code == 200:
                    applied.append(f"framesize={resolution_key}")
                else:
                    errors.append(f"HTTP {resp.status_code} on framesize")
            except requests.RequestException as exc:
                errors.append(str(exc))

        if jpeg_quality is not None:
            # Map web JPEG quality (20..95, higher=better) to OV2640 scale (63..10, lower=better)
            ov_quality = max(10, min(63, int(round(63 - ((jpeg_quality - 20) / 75.0) * 53))))
            try:
                resp = requests.get(
                    control_base,
                    params={"var": "quality", "val": ov_quality},
                    timeout=2.0,
                )
                if resp.status_code == 200:
                    applied.append(f"quality={ov_quality}")
            except requests.RequestException:
                pass

        return {
            "hardware_applied": len(applied) > 0,
            "applied": applied,
            "detail": "; ".join(errors) if errors else "OK",
        }

    def _close_active_response(self):
        with self._lock:
            resp = self._active_response
            self._active_response = None
        if resp is not None:
            try:
                resp.close()
            except Exception:
                pass

    def _capture_loop(self):
        while not self._stop_event.is_set():
            self._state_event.clear()

            if not self.enabled:
                with self._lock:
                    self.is_connected = False
                    self.connection_state = "DISABLED"
                    self.fps = 0.0
                    self._latest_frame = None
                self._state_event.wait(timeout=1.0)
                continue

            url = self.stream_url
            if not url:
                with self._lock:
                    self.is_connected = False
                    self.connection_state = "DISCONNECTED"
                    self.last_error = "No CAMERA_URL configured"
                self._state_event.wait(timeout=Config.CAMERA_RECONNECT_INTERVAL)
                continue

            self._read_mjpeg_stream(url)

            if self._stop_event.is_set():
                break

            with self._lock:
                self.is_connected = False
                self.fps = 0.0
                self._latest_frame = None
                if not self.enabled:
                    self.connection_state = "DISABLED"

            if not self.enabled:
                continue

            if not self.auto_reconnect:
                self._state_event.wait(timeout=1.0)
                continue

            self._state_event.wait(timeout=Config.CAMERA_RECONNECT_INTERVAL)

    def _read_mjpeg_stream(self, url: str):
        with self._lock:
            if not self.enabled:
                return
            self.connection_state = "RECONNECTING" if self._has_attempted else "CONNECTING"
            self._has_attempted = True

        try:
            response = requests.get(
                url,
                stream=True,
                timeout=(Config.CAMERA_CONNECT_TIMEOUT, Config.CAMERA_READ_TIMEOUT),
            )
            with self._lock:
                if not self.enabled or self._stop_event.is_set():
                    response.close()
                    return
                self._active_response = response

            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "").lower()
            logger.info(f"Connected to ESP32-CAM HTTP stream at {url} ({content_type})")

            buffer = bytearray()
            for chunk in response.iter_content(chunk_size=4096):
                if self._stop_event.is_set() or self._state_event.is_set() or not self.enabled:
                    break
                if not chunk:
                    continue

                buffer.extend(chunk)
                start = buffer.find(b"\xff\xd8")
                end = buffer.find(b"\xff\xd9", start + 2) if start != -1 else -1

                while start != -1 and end != -1:
                    jpg_bytes = bytes(buffer[start : end + 2])
                    del buffer[: end + 2]

                    arr = np.frombuffer(jpg_bytes, dtype=np.uint8)
                    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                    if frame is not None and self.enabled:
                        self._store_frame(frame)

                    start = buffer.find(b"\xff\xd8")
                    end = buffer.find(b"\xff\xd9", start + 2) if start != -1 else -1

                if len(buffer) > 1024 * 1024:
                    buffer.clear()

        except requests.exceptions.ConnectTimeout as exc:
            if self.enabled and not self._state_event.is_set() and not self._stop_event.is_set():
                self._set_disconnected("DISCONNECTED", f"Connection timeout: {exc}")
        except requests.exceptions.ReadTimeout as exc:
            if self.enabled and not self._state_event.is_set() and not self._stop_event.is_set():
                self._set_disconnected("DISCONNECTED", f"Stream read timeout: {exc}")
        except requests.RequestException as exc:
            if self.enabled and not self._state_event.is_set() and not self._stop_event.is_set():
                self._set_disconnected("DISCONNECTED", str(exc))
        except Exception as exc:
            if self.enabled and not self._state_event.is_set() and not self._stop_event.is_set():
                self._set_disconnected("ERROR", str(exc))
                logger.warning(f"Unexpected camera worker error: {exc}")
        finally:
            self._close_active_response()
            with self._lock:
                self.is_connected = False
                if not self.enabled:
                    self.connection_state = "DISABLED"
                elif self.connection_state == "CONNECTED":
                    self.connection_state = "DISCONNECTED"

    def _set_disconnected(self, state: str, error_msg: str):
        with self._lock:
            self.is_connected = False
            self.connection_state = state if self.enabled else "DISABLED"
            self.last_error = error_msg if self.enabled else None
            self.fps = 0.0
            self._latest_frame = None

    def _store_frame(self, frame):
        """Stores only the newest decoded frame thread-safely without cropping or zooming."""
        h, w = frame.shape[:2]
        now = time.time()
        now_iso = datetime.now(timezone.utc).isoformat()

        with self._lock:
            if not self.enabled:
                return
            self._frame_count += 1
            elapsed = now - self._last_fps_ts
            if elapsed >= 1.0:
                self.fps = round(self._frame_count / elapsed, 1)
                self._frame_count = 0
                self._last_fps_ts = now

            self.is_connected = True
            self.connection_state = "CONNECTED"
            self.last_error = None
            self.last_frame_timestamp = now_iso
            self.last_frame_epoch = now
            self.resolution = {"width": int(w), "height": int(h), "label": f"{w}x{h}"}
            self._latest_frame = frame
            self._frame_seq += 1

    def get_latest_frame(self):
        """Returns (frame_copy, frame_seq) or (None, 0) if disabled or disconnected."""
        with self._lock:
            if not self.enabled or not self.is_connected or self._latest_frame is None:
                return None, 0
            return self._latest_frame.copy(), self._frame_seq

    def generate_raw_mjpeg_stream(self):
        """Yields raw multipart JPEG frames for multiple dashboard viewers."""
        last_sent_seq = -1
        while not self._stop_event.is_set() and self.enabled:
            frame, seq = self.get_latest_frame()
            if frame is None:
                break

            if seq == last_sent_seq:
                time.sleep(0.015)
                continue

            last_sent_seq = seq
            ret, jpeg = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), self.jpeg_quality])
            if ret:
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n" + jpeg.tobytes() + b"\r\n"
                )
            time.sleep(0.01)

    def get_status(self):
        with self._lock:
            return {
                "enabled": self.enabled,
                "connected": self.is_connected and self.enabled,
                "connection_state": "DISABLED" if not self.enabled else self.connection_state,
                "stream_url": self.stream_url,
                "last_error": self.last_error,
                "last_frame_timestamp": self.last_frame_timestamp,
                "fps": self.fps if self.enabled else 0.0,
                "resolution": self.resolution["label"] if self.resolution else None,
                "resolution_detail": self.resolution,
                "target_resolution": self.target_resolution,
                "jpeg_quality": self.jpeg_quality,
                "auto_reconnect": self.auto_reconnect,
            }


camera_service = CameraService()
