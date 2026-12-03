import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import cv2

os.environ.setdefault("YOLO_CONFIG_DIR", str(Path(tempfile.gettempdir()) / "Ultralytics"))

DEMO_DIR = os.path.dirname(os.path.abspath(__file__))
if DEMO_DIR not in sys.path:
    sys.path.insert(0, DEMO_DIR)

from ultralytics import YOLO
from config import DemoConfig
from demo_camera import demo_camera

CLASS_COLOR_OVERRIDES = {
    "person": "#2563EB",
    "bottle": "#16A34A",
    "cell phone": "#9333EA",
    "mobile phone": "#9333EA",
    "laptop": "#0891B2",
    "chair": "#EA580C",
    "backpack": "#CA8A04",
    "car": "#DB2777",
}
FALLBACK_PALETTE = [
    "#0284C7", "#059669", "#7C3AED", "#D97706", "#0D9488",
    "#E11D48", "#4F46E5", "#65A30D", "#C026D3", "#0369A1",
]


def get_class_color_hex(label: str, class_id: int = 0) -> str:
    key = (label or "").strip().lower()
    if key in CLASS_COLOR_OVERRIDES:
        return CLASS_COLOR_OVERRIDES[key]
    return FALLBACK_PALETTE[abs(int(class_id)) % len(FALLBACK_PALETTE)]


def hex_to_bgr(hex_color: str) -> tuple:
    h = hex_color.lstrip("#")
    return (int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16))


def format_display_label(raw_label: str) -> str:
    key = (raw_label or "").strip().lower()
    if key == "cell phone":
        return "Mobile phone"
    return raw_label[:1].upper() + raw_label[1:] if raw_label else "Unknown"


class DemoDetectionService:
    """
    Read-only YOLO26n inference over harmless prerecorded demonstration footage.
    Uses only standard pretrained COCO classes (no custom hazardous-prop model).
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._worker_thread = None

        self.model = None
        self.model_loaded = False
        self.model_error = None
        self.model_name = DemoConfig.MODEL_NAME
        self.confidence = DemoConfig.DETECTION_CONFIDENCE
        self.inference_size = DemoConfig.INFERENCE_SIZE
        self.device = DemoConfig.DEVICE

        self._annotated_frame = None
        self._annotated_seq = 0
        self._detections = []
        self._class_summary = []
        self._inference_latency_ms = 0.0
        self._inference_fps = 0.0
        self._proc_count = 0
        self._last_fps_ts = time.time()

    def load_model(self) -> bool:
        if self.model_loaded and self.model is not None:
            return True
        try:
            self.model = YOLO(DemoConfig.MODEL_PATH)
            self.model_loaded = True
            self.model_error = None
            return True
        except Exception as exc:
            self.model = None
            self.model_loaded = False
            self.model_error = str(exc)
            return False

    def start(self):
        self.load_model()
        with self._lock:
            if self._worker_thread is not None and self._worker_thread.is_alive():
                return
            self._stop_event.clear()
            self._worker_thread = threading.Thread(
                target=self._inference_loop, name="DemoYoloWorker", daemon=True
            )
            self._worker_thread.start()

    def shutdown(self):
        was_running = self._worker_thread is not None and self._worker_thread.is_alive()
        self._stop_event.set()
        if was_running:
            self._worker_thread.join(timeout=2.0)

    def _inference_loop(self):
        last_seq = -1
        while not self._stop_event.is_set():
            if not demo_camera.enabled:
                with self._lock:
                    self._detections = []
                    self._class_summary = []
                    self._annotated_frame = None
                    self._inference_fps = 0.0
                    self._inference_latency_ms = 0.0
                time.sleep(0.2)
                continue

            frame, seq = demo_camera.get_latest_frame()
            if frame is None:
                time.sleep(0.05)
                continue
            if seq == last_seq:
                time.sleep(0.02)
                continue

            last_seq = seq
            self.run_inference_on_frame(frame, seq=seq)

    def run_inference_on_frame(self, raw_frame, seq: int = 0):
        h, w = raw_frame.shape[:2]
        t0 = time.perf_counter()
        detections = []

        if self.model_loaded and self.model is not None:
            results = self.model.predict(
                source=raw_frame,
                conf=self.confidence,
                imgsz=self.inference_size,
                device=self.device,
                verbose=False,
            )
            names = self.model.names
            for res in results:
                if res.boxes is None:
                    continue
                for box in res.boxes:
                    cls_id = int(box.cls[0].item())
                    score = float(box.conf[0].item())
                    raw_label = (
                        names.get(cls_id, str(cls_id))
                        if isinstance(names, dict)
                        else str(names[cls_id])
                    )
                    label = format_display_label(raw_label)
                    color = get_class_color_hex(raw_label, cls_id)
                    x1, y1, x2, y2 = [int(round(v)) for v in box.xyxy[0].tolist()]
                    detections.append({
                        "class_id": cls_id,
                        "raw_class": raw_label,
                        "label": label,
                        "confidence": round(score, 3),
                        "confidence_pct": round(score * 100.0, 1),
                        "color": color,
                        "is_demo_prop": False,
                        "simulated_alert": False,
                        "bbox": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
                    })

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        annotated = raw_frame.copy()
        summary_map = {}

        for det in detections:
            x1 = max(0, min(w - 1, det["bbox"]["x1"]))
            y1 = max(0, min(h - 1, det["bbox"]["y1"]))
            x2 = max(0, min(w - 1, det["bbox"]["x2"]))
            y2 = max(0, min(h - 1, det["bbox"]["y2"]))
            bgr = hex_to_bgr(det["color"])
            cv2.rectangle(annotated, (x1, y1), (x2, y2), bgr, 2)
            text = f"{det['label']} {det['confidence_pct']:.0f}%"
            (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.48, 1)
            cv2.rectangle(annotated, (x1, max(0, y1 - th - 8)), (min(w, x1 + tw + 10), y1), bgr, -1)
            cv2.putText(
                annotated,
                text,
                (x1 + 5, max(th + 2, y1 - 4)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.48,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

            lbl = det["label"]
            if lbl not in summary_map:
                summary_map[lbl] = {
                    "label": lbl,
                    "count": 0,
                    "color": det["color"],
                    "max_confidence_pct": det["confidence_pct"],
                    "is_demo_prop": False,
                }
            summary_map[lbl]["count"] += 1
            summary_map[lbl]["max_confidence_pct"] = max(
                summary_map[lbl]["max_confidence_pct"], det["confidence_pct"]
            )

        summary = sorted(summary_map.values(), key=lambda x: (-x["count"], x["label"]))
        now = time.time()
        with self._lock:
            self._proc_count += 1
            elapsed = now - self._last_fps_ts
            if elapsed >= 1.0:
                self._inference_fps = round(self._proc_count / elapsed, 1)
                self._proc_count = 0
                self._last_fps_ts = now
            self._annotated_frame = annotated
            self._annotated_seq = seq
            self._detections = detections
            self._class_summary = summary
            self._inference_latency_ms = latency_ms

        return annotated, detections

    def get_latest_annotated_frame(self):
        with self._lock:
            if self._annotated_frame is None:
                return None, 0
            return self._annotated_frame.copy(), self._annotated_seq

    def generate_processed_mjpeg_stream(self):
        last_seq = -1
        while not self._stop_event.is_set() and demo_camera.enabled:
            if not demo_camera.is_connected:
                break
            frame, seq = self.get_latest_annotated_frame()
            if frame is None:
                frame, seq = demo_camera.get_latest_frame()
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

    def get_detections(self):
        with self._lock:
            return {
                "detections": list(self._detections),
                "class_summary": list(self._class_summary),
                "count": len(self._detections),
                "classes_detected": len(self._class_summary),
                "simulated_demo_alerts": [],
                "model": self.model_name,
                "model_mode": "pretrained",
                "total_supported_classes": len(self.model.names) if self.model is not None else 80,
                "confidence_threshold": self.confidence,
            }

    def get_metrics(self):
        cam = demo_camera.get_status()
        with self._lock:
            active = bool(cam["enabled"] and cam["connected"] and self.model_loaded)
            return {
                "camera_enabled": cam["enabled"],
                "camera_connected": cam["connected"],
                "inference_active": active,
                "camera_fps": cam["fps"],
                "inference_fps": self._inference_fps if active else 0.0,
                "inference_latency_ms": self._inference_latency_ms if active else 0.0,
                "resolution": cam["resolution"],
                "raw_resolution": cam["resolution"],
                "processed_resolution": cam["resolution"],
                "model_name": self.model_name,
                "model_mode": "pretrained",
                "model_loaded": self.model_loaded,
                "model_error": self.model_error,
                "custom_model_loaded": False,
                "total_supported_classes": len(self.model.names) if self.model is not None else 80,
                "device": self.device,
                "cuda_available": False,
                "inference_size": self.inference_size,
                "confidence_threshold": self.confidence,
                "detected_count": len(self._detections) if active else 0,
                "classes_detected": len(self._class_summary) if active else 0,
                "demo_mode": True,
                "read_only": True,
            }


demo_detection = DemoDetectionService()
