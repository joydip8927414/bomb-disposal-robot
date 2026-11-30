import os
from pathlib import Path
import tempfile
import threading
import time
import cv2

# Ensure Ultralytics stores runtime settings in a writable temp directory
os.environ.setdefault("YOLO_CONFIG_DIR", str(Path(tempfile.gettempdir()) / "Ultralytics"))

import torch
from ultralytics import YOLO
from config import Config
from services.camera_service import camera_service
from services.custom_prop_service import custom_prop_service
from utils.logger import logger

# Exact consistent hex colors requested for primary classes
CLASS_COLOR_OVERRIDES = {
    "person": "#2563EB",
    "bottle": "#16A34A",
    "cell phone": "#9333EA",
    "mobile phone": "#9333EA",
    "laptop": "#0891B2",
    "chair": "#EA580C",
    "backpack": "#CA8A04",
    "car": "#DB2777",
    "marked demonstration prop": "#EF4444",
}

DISPLAY_LABEL_ALIASES = {
    "cell phone": "Mobile phone",
}

# Distinct fallback palette for the remaining standard COCO classes
FALLBACK_PALETTE = [
    "#0284C7", "#059669", "#7C3AED", "#D97706", "#0D9488",
    "#E11D48", "#4F46E5", "#65A30D", "#C026D3", "#0369A1",
    "#B45309", "#15803D", "#6D28D9", "#BE185D", "#0F766E",
    "#1D4ED8", "#4338CA", "#A16207", "#047857", "#9D174D",
]


def get_class_color_hex(label: str, class_id: int = 0) -> str:
    key = (label or "").strip().lower()
    if key in CLASS_COLOR_OVERRIDES:
        return CLASS_COLOR_OVERRIDES[key]
    return FALLBACK_PALETTE[abs(int(class_id)) % len(FALLBACK_PALETTE)]


def hex_to_bgr(hex_color: str) -> tuple:
    h = hex_color.lstrip("#")
    r = int(h[0:2], 16)
    g = int(h[2:4], 16)
    b = int(h[4:6], 16)
    return (b, g, r)


def format_display_label(raw_label: str) -> str:
    key = (raw_label or "").strip().lower()
    if key in DISPLAY_LABEL_ALIASES:
        return DISPLAY_LABEL_ALIASES[key]
    return raw_label[:1].upper() + raw_label[1:] if raw_label else "Unknown"


class DetectionService:
    """
    Real-time YOLO26n multi-class object detection service.
    - Enables all 80 standard COCO object classes simultaneously
    - Assigns deterministic colors per class matching the React detection panel
    - Supports optional separate custom educational demonstration prop model
    - Preserves original frame dimensions (no cropping, no digital zoom)
    - Completely decoupled from motor/arm actuation
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._worker_thread = None

        self.model = None
        self.model_loaded = False
        self.model_error = None
        self.model_name = Config.MODEL_NAME
        self.model_mode = "pretrained"  # 'pretrained' | 'custom' | 'combined'
        self.confidence = Config.DETECTION_CONFIDENCE
        self.inference_size = Config.INFERENCE_SIZE
        self.device = self._resolve_device(Config.DEVICE)

        self._annotated_frame = None
        self._annotated_seq = 0
        self._detections = []
        self._class_summary = []
        self._simulated_demo_alerts = []
        self._raw_resolution = None
        self._processed_resolution = None
        self._inference_latency_ms = 0.0
        self._inference_fps = 0.0
        self._proc_count = 0
        self._last_fps_ts = time.time()

    @staticmethod
    def _resolve_device(requested_device: str) -> str:
        req = (requested_device or "cpu").strip().lower()
        if req.startswith("cuda") and torch.cuda.is_available():
            return req
        return "cpu"

    def load_model(self):
        """Loads pretrained YOLO26n once and checks for optional custom demonstration weights."""
        with self._lock:
            if self.model is not None:
                return True
            try:
                logger.info(f"Loading YOLO26 model '{Config.MODEL_PATH}' on device={self.device}...")
                self.model = YOLO(Config.MODEL_PATH)
                self.model_loaded = True
                self.model_error = None
                logger.info(
                    f"YOLO26 model '{self.model_name}' initialized successfully "
                    f"({len(self.model.names)} COCO classes, conf={self.confidence}, "
                    f"imgsz={self.inference_size}, device={self.device})"
                )
            except Exception as exc:
                self.model_loaded = False
                self.model_error = str(exc)
                logger.error(f"Failed to load YOLO26 model '{Config.MODEL_PATH}': {exc}")
                return False

        # Load custom educational demonstration model only if weights exist
        custom_prop_service.load_model()
        return True

    def start(self):
        self.load_model()
        with self._lock:
            if self._worker_thread is not None and self._worker_thread.is_alive():
                return
            self._stop_event.clear()
            self._worker_thread = threading.Thread(
                target=self._inference_loop, name="YOLO26Inference", daemon=True
            )
            self._worker_thread.start()
            logger.info("DetectionService background worker started.")

    def shutdown(self):
        was_running = self._worker_thread is not None and self._worker_thread.is_alive()
        self._stop_event.set()
        if was_running:
            self._worker_thread.join(timeout=2.0)
            try:
                logger.info("DetectionService worker stopped cleanly.")
            except ValueError:
                pass

    def configure(self, confidence=None, inference_size=None, model_mode=None, device=None):
        with self._lock:
            if confidence is not None:
                self.confidence = max(0.05, min(0.95, float(confidence)))
            if inference_size is not None:
                self.inference_size = int(inference_size)
            if model_mode in ("pretrained", "custom", "combined"):
                self.model_mode = model_mode
            if device is not None:
                self.device = self._resolve_device(device)

    def _inference_loop(self):
        last_seq = -1
        while not self._stop_event.is_set():
            if not camera_service.enabled:
                with self._lock:
                    self._annotated_frame = None
                    self._detections = []
                    self._class_summary = []
                    self._simulated_demo_alerts = []
                    self._inference_fps = 0.0
                    self._inference_latency_ms = 0.0
                last_seq = -1
                time.sleep(0.1)
                continue

            raw_frame, seq = camera_service.get_latest_frame()

            if raw_frame is None:
                with self._lock:
                    self._annotated_frame = None
                    self._detections = []
                    self._class_summary = []
                    self._simulated_demo_alerts = []
                    self._inference_fps = 0.0
                    self._inference_latency_ms = 0.0
                last_seq = -1
                time.sleep(0.05)
                continue

            if seq == last_seq:
                time.sleep(0.01)
                continue
            last_seq = seq

            if not self.model_loaded or self.model is None:
                time.sleep(0.2)
                continue

            self.run_inference_on_frame(raw_frame, seq)

    def run_inference_on_frame(self, raw_frame, seq: int = 1):
        """
        Runs full 80-class YOLO26n inference on raw_frame without cropping or zooming.
        Preserves exact input resolution and draws color-coded boxes per class.
        """
        with self._lock:
            conf = self.confidence
            imgsz = self.inference_size
            device = self.device
            model = self.model
            mode = self.model_mode

        if model is None or raw_frame is None:
            return raw_frame, []

        h, w = raw_frame.shape[:2]
        raw_res_str = f"{w}x{h}"

        t0 = time.perf_counter()
        detections = []

        # 1. Pretrained YOLO26n across ALL 80 standard COCO classes
        if mode in ("pretrained", "combined"):
            results = model.predict(
                raw_frame,
                imgsz=imgsz,
                conf=conf,
                device=device,
                verbose=False,
            )
            if results and len(results) > 0:
                res = results[0]
                names = res.names or model.names
                boxes = res.boxes
                if boxes is not None and len(boxes) > 0:
                    for box in boxes:
                        x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
                        cls_id = int(box.cls[0].item())
                        score = float(box.conf[0].item())
                        raw_label = str(names.get(cls_id, f"class_{cls_id}"))
                        display_label = format_display_label(raw_label)
                        hex_color = get_class_color_hex(raw_label, cls_id)
                        pct = round(score * 100.0, 1)

                        detections.append({
                            "class_id": cls_id,
                            "raw_class": raw_label,
                            "label": display_label,
                            "confidence": round(score, 3),
                            "confidence_pct": pct,
                            "color": hex_color,
                            "is_demo_prop": False,
                            "simulated_alert": False,
                            "bbox": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
                        })

        # 2. Optional separate custom educational demonstration prop model
        if mode in ("custom", "combined") and custom_prop_service.model_loaded:
            prop_dets = custom_prop_service.detect_props(
                raw_frame, conf=conf, imgsz=imgsz, device=device
            )
            detections.extend(prop_dets)

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)

        # Draw bounding boxes on full-size copy of raw_frame (no cropping/zooming)
        annotated = raw_frame.copy()
        summary_map = {}
        demo_alerts = []

        for det in detections:
            x1, y1, x2, y2 = (
                max(0, min(w - 1, det["bbox"]["x1"])),
                max(0, min(h - 1, det["bbox"]["y1"])),
                max(0, min(w - 1, det["bbox"]["x2"])),
                max(0, min(h - 1, det["bbox"]["y2"])),
            )
            bgr_color = hex_to_bgr(det["color"])
            cv2.rectangle(annotated, (x1, y1), (x2, y2), bgr_color, 2)

            text = f"{det['label']} {det['confidence_pct']:.0f}%"
            (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.48, 1)
            label_y1 = max(0, y1 - th - 8)
            cv2.rectangle(
                annotated,
                (x1, label_y1),
                (min(w, x1 + tw + 10), y1),
                bgr_color,
                -1,
            )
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
                    "is_demo_prop": det["is_demo_prop"],
                }
            summary_map[lbl]["count"] += 1
            if det["confidence_pct"] > summary_map[lbl]["max_confidence_pct"]:
                summary_map[lbl]["max_confidence_pct"] = det["confidence_pct"]

            if det["simulated_alert"]:
                demo_alerts.append({
                    "label": det["label"],
                    "confidence_pct": det["confidence_pct"],
                    "color": det["color"],
                    "simulated": True,
                    "message": (
                        f"SIMULATED DEMO ALERT: Marked educational prop detected "
                        f"({det['confidence_pct']}%). Visual demo only — actuators remain disconnected."
                    ),
                })

        class_summary = sorted(
            summary_map.values(),
            key=lambda item: (-item["count"], item["label"]),
        )
        ah, aw = annotated.shape[:2]
        proc_res_str = f"{aw}x{ah}"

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
            self._class_summary = class_summary
            self._simulated_demo_alerts = demo_alerts
            self._raw_resolution = raw_res_str
            self._processed_resolution = proc_res_str
            self._inference_latency_ms = latency_ms

        return annotated, detections

    def get_latest_annotated_frame(self):
        with self._lock:
            if self._annotated_frame is None:
                return None, 0
            return self._annotated_frame.copy(), self._annotated_seq

    def generate_processed_mjpeg_stream(self):
        last_sent_seq = -1
        while not self._stop_event.is_set() and camera_service.enabled:
            if not camera_service.is_connected:
                break

            frame, seq = self.get_latest_annotated_frame()
            if frame is None:
                frame, seq = camera_service.get_latest_frame()
                if frame is None:
                    break

            if seq == last_sent_seq:
                time.sleep(0.015)
                continue

            last_sent_seq = seq
            ret, jpeg = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), camera_service.jpeg_quality])
            if ret:
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n" + jpeg.tobytes() + b"\r\n"
                )
            time.sleep(0.01)

    def get_detections(self):
        with self._lock:
            return {
                "detections": list(self._detections),
                "class_summary": list(self._class_summary),
                "count": len(self._detections),
                "classes_detected": len(self._class_summary),
                "simulated_demo_alerts": list(self._simulated_demo_alerts),
                "model": self.model_name,
                "model_mode": self.model_mode,
                "total_supported_classes": len(self.model.names) if self.model is not None else 80,
                "confidence_threshold": self.confidence,
            }

    def get_metrics(self):
        cam_status = camera_service.get_status()
        with self._lock:
            active = bool(cam_status["enabled"] and cam_status["connected"] and self.model_loaded)
            return {
                "camera_enabled": cam_status["enabled"],
                "camera_connected": cam_status["connected"],
                "inference_active": active,
                "camera_fps": cam_status["fps"],
                "inference_fps": self._inference_fps if active else 0.0,
                "inference_latency_ms": self._inference_latency_ms if active else 0.0,
                "resolution": cam_status["resolution"],
                "raw_resolution": self._raw_resolution or cam_status["resolution"],
                "processed_resolution": self._processed_resolution or cam_status["resolution"],
                "model_name": self.model_name,
                "model_mode": self.model_mode,
                "model_loaded": self.model_loaded,
                "model_error": self.model_error,
                "custom_model_loaded": custom_prop_service.model_loaded,
                "total_supported_classes": len(self.model.names) if self.model is not None else 80,
                "device": self.device,
                "cuda_available": torch.cuda.is_available(),
                "inference_size": self.inference_size,
                "confidence_threshold": self.confidence,
                "detected_count": len(self._detections) if active else 0,
                "classes_detected": len(self._class_summary) if active else 0,
            }


detection_service = DetectionService()
