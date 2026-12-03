from datetime import datetime, timezone
from pathlib import Path
import threading
import time
import cv2
from config import BASE_DIR, DemoConfig


class DemoCameraService:
    """
    Isolated demonstration video source serving prerecorded harmless classroom footage
    (or an explicitly configured separate non-robotic local webcam).
    Never connects to the physical ESP32-CAM or robotic rover network.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._state_event = threading.Event()
        self._worker_thread = None

        self.enabled = True
        self.is_connected = False
        self.connection_state = "CONNECTING"
        self.last_error = None
        self.last_frame_timestamp = None
        self.fps = 0.0
        self.resolution = None
        self._latest_frame = None
        self._frame_seq = 0
        self._frame_count = 0
        self._last_fps_ts = time.time()

    def _resolve_media_path(self) -> Path:
        raw = Path(DemoConfig.DEMO_MEDIA_PATH)
        return raw if raw.is_absolute() else (BASE_DIR / raw)

    def start(self):
        with self._lock:
            if self._worker_thread is not None and self._worker_thread.is_alive():
                return
            self._stop_event.clear()
            self._worker_thread = threading.Thread(
                target=self._playback_loop, name="DemoMediaLoop", daemon=True
            )
            self._worker_thread.start()

    def shutdown(self):
        was_running = self._worker_thread is not None and self._worker_thread.is_alive()
        self._stop_event.set()
        self._state_event.set()
        if was_running:
            self._worker_thread.join(timeout=2.0)

    def enable(self):
        with self._lock:
            self.enabled = True
            self.last_error = None
            if not self.is_connected:
                self.connection_state = "CONNECTING"
        self.start()
        self._state_event.set()
        return self.get_status()

    def disable(self):
        with self._lock:
            self.enabled = False
            self.is_connected = False
            self.connection_state = "DISABLED"
            self.fps = 0.0
            self._latest_frame = None
        self._state_event.set()
        return self.get_status()

    def _open_capture(self):
        src = DemoConfig.DEMO_SOURCE.lower()
        if src.startswith("webcam:"):
            idx = int(src.split(":", 1)[1])
            return cv2.VideoCapture(idx), f"demo://webcam/{idx}"

        media_path = self._resolve_media_path()
        if not media_path.exists():
            return None, str(media_path)
        return cv2.VideoCapture(str(media_path)), f"demo://prerecorded/{media_path.name}"

    def _playback_loop(self):
        target_interval = 1.0 / max(1.0, DemoConfig.DEMO_PLAYBACK_FPS)
        while not self._stop_event.is_set():
            self._state_event.clear()
            if not self.enabled:
                self._state_event.wait(timeout=0.5)
                continue

            cap, label = self._open_capture()
            if cap is None or not cap.isOpened():
                with self._lock:
                    self.is_connected = False
                    self.connection_state = "DISCONNECTED"
                    self.last_error = f"Demo media unavailable: {label}"
                    self.fps = 0.0
                if cap is not None:
                    cap.release()
                self._state_event.wait(timeout=2.0)
                continue

            try:
                while not self._stop_event.is_set() and self.enabled:
                    t0 = time.perf_counter()
                    ok, frame = cap.read()
                    if not ok or frame is None:
                        # Seamless loop for prerecorded MP4 clip
                        if not DemoConfig.DEMO_SOURCE.lower().startswith("webcam:"):
                            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                            ok, frame = cap.read()
                        if not ok or frame is None:
                            break

                    self._store_frame(frame)
                    elapsed = time.perf_counter() - t0
                    sleep_for = max(0.01, target_interval - elapsed)
                    self._state_event.wait(timeout=sleep_for)
            finally:
                cap.release()

    def _store_frame(self, frame):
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
            self.resolution = {"width": int(w), "height": int(h), "label": f"{w}x{h}"}
            self._latest_frame = frame
            self._frame_seq += 1

    def get_latest_frame(self):
        with self._lock:
            if not self.enabled or not self.is_connected or self._latest_frame is None:
                return None, 0
            return self._latest_frame.copy(), self._frame_seq

    def generate_raw_mjpeg_stream(self):
        last_seq = -1
        while not self._stop_event.is_set() and self.enabled:
            frame, seq = self.get_latest_frame()
            if frame is None:
                break
            if seq == last_seq:
                time.sleep(0.02)
                continue
            last_seq = seq
            ok, jpg = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), DemoConfig.JPEG_QUALITY])
            if ok:
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n" + jpg.tobytes() + b"\r\n"
                )
            time.sleep(0.015)

    def get_status(self):
        media_name = Path(DemoConfig.DEMO_MEDIA_PATH).name
        with self._lock:
            return {
                "enabled": self.enabled,
                "connected": self.is_connected and self.enabled,
                "connection_state": "DISABLED" if not self.enabled else self.connection_state,
                "stream_url": f"demo://{DemoConfig.DEMO_SOURCE}/{media_name}",
                "last_error": self.last_error,
                "last_frame_timestamp": self.last_frame_timestamp,
                "fps": self.fps if self.enabled else 0.0,
                "resolution": self.resolution["label"] if self.resolution else None,
                "resolution_detail": self.resolution,
                "target_resolution": "VGA",
                "jpeg_quality": DemoConfig.JPEG_QUALITY,
                "auto_reconnect": True,
                "demo_mode": True,
                "read_only": True,
            }


demo_camera = DemoCameraService()
