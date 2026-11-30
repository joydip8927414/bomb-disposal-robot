import os
from pathlib import Path
import threading
import cv2
from ultralytics import YOLO
from config import Config
from utils.logger import logger

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
DEMO_PROP_COLOR_HEX = "#EF4444"


class CustomPropService:
    """
    Manages the separate educational demonstration model workflow for
    clearly marked, harmless classroom demonstration props.
    - Never alters the pretrained YOLO26n model
    - Validates user-provided datasets before training or evaluation
    - Never fabricates precision, recall, or training metrics when data is missing
    - Emits simulated demonstration alerts only (decoupled from actuators)
    """

    def __init__(self):
        self._lock = threading.Lock()
        self.dataset_dir = Path(Config.DEMO_DATASET_DIR)
        self.model_path = Path(Config.CUSTOM_MODEL_PATH)
        self.model_name = Config.CUSTOM_MODEL_NAME

        self.model = None
        self.model_loaded = False
        self.model_error = None
        self.last_evaluation = None

    def load_model(self) -> bool:
        with self._lock:
            if not self.model_path.exists():
                self.model = None
                self.model_loaded = False
                self.model_error = (
                    f"Custom demonstration model not trained yet ({self.model_path.name} not found)."
                )
                return False

            if self.model is not None:
                return True

            try:
                self.model = YOLO(str(self.model_path))
                self.model_loaded = True
                self.model_error = None
                logger.info(f"Loaded custom demonstration model: {self.model_path}")
                return True
            except Exception as exc:
                self.model = None
                self.model_loaded = False
                self.model_error = str(exc)
                logger.error(f"Failed to load custom demonstration model: {exc}")
                return False

    def validate_dataset(self) -> dict:
        """
        Validates the educational demonstration dataset directory structure,
        image readability, and YOLO bounding-box label integrity.
        """
        issues = []
        missing_requirements = []

        data_yaml = self.dataset_dir / "data.yaml"
        if not data_yaml.exists():
            missing_requirements.append(f"Missing dataset manifest: {data_yaml}")

        split_stats = {}
        for split in ("train", "val"):
            img_dir = self.dataset_dir / "images" / split
            lbl_dir = self.dataset_dir / "labels" / split

            if not img_dir.exists():
                missing_requirements.append(f"Missing folder: images/{split}")
                split_stats[split] = {"images": 0, "labels": 0, "valid_pairs": 0}
                continue
            if not lbl_dir.exists():
                missing_requirements.append(f"Missing folder: labels/{split}")
                split_stats[split] = {"images": 0, "labels": 0, "valid_pairs": 0}
                continue

            images = [
                p for p in img_dir.iterdir()
                if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
            ]
            labels = [p for p in lbl_dir.iterdir() if p.is_file() and p.suffix.lower() == ".txt"]

            valid_pairs = 0
            for img_path in images:
                lbl_path = lbl_dir / f"{img_path.stem}.txt"
                if not lbl_path.exists():
                    issues.append(f"Missing label file for {split}/{img_path.name}")
                    continue

                # Quick readability check
                img = cv2.imread(str(img_path))
                if img is None:
                    issues.append(f"Unreadable image file: {split}/{img_path.name}")
                    continue

                # Validate YOLO label rows
                try:
                    lines = [ln.strip() for ln in lbl_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
                    row_ok = True
                    for ln in lines:
                        parts = ln.split()
                        if len(parts) != 5:
                            row_ok = False
                            break
                        cls_id = int(parts[0])
                        coords = [float(v) for v in parts[1:]]
                        if cls_id < 0 or any(v < 0.0 or v > 1.0 for v in coords):
                            row_ok = False
                            break
                    if row_ok:
                        valid_pairs += 1
                    else:
                        issues.append(f"Invalid YOLO label format in {split}/{lbl_path.name}")
                except Exception:
                    issues.append(f"Failed parsing label file {split}/{lbl_path.name}")

            split_stats[split] = {
                "images": len(images),
                "labels": len(labels),
                "valid_pairs": valid_pairs,
            }

        train_count = split_stats.get("train", {}).get("valid_pairs", 0)
        val_count = split_stats.get("val", {}).get("valid_pairs", 0)

        if train_count == 0:
            missing_requirements.append(
                "No labeled training images of harmless classroom props found in datasets/demo_props/images/train."
            )
        if val_count == 0:
            missing_requirements.append(
                "No labeled validation images found in datasets/demo_props/images/val."
            )

        is_valid = (
            data_yaml.exists()
            and train_count > 0
            and val_count > 0
            and len(issues) == 0
        )

        return {
            "dataset_dir": str(self.dataset_dir),
            "data_yaml_exists": data_yaml.exists(),
            "dataset_ready": is_valid,
            "splits": split_stats,
            "issues": issues[:20],
            "missing_requirements": missing_requirements,
        }

    def evaluate_model(self) -> dict:
        """
        Runs genuine Ultralytics validation on the custom demonstration model.
        Refuses to invent precision/recall metrics if model or dataset is missing.
        """
        validation = self.validate_dataset()
        if not validation["dataset_ready"]:
            return {
                "evaluated": False,
                "reason": "Validation dataset is missing or incomplete.",
                "missing_requirements": validation["missing_requirements"],
                "metrics": None,
            }

        if not self.load_model() or self.model is None:
            return {
                "evaluated": False,
                "reason": self.model_error or "Custom demonstration model weights are not available.",
                "missing_requirements": [f"Train custom model first so {self.model_path.name} exists."],
                "metrics": None,
            }

        data_yaml = str(self.dataset_dir / "data.yaml")
        results = self.model.val(
            data=data_yaml,
            imgsz=Config.INFERENCE_SIZE,
            device=Config.DEVICE,
            verbose=False,
        )
        metrics_dict = {
            "precision": round(float(results.box.mp), 4),
            "recall": round(float(results.box.mr), 4),
            "map50": round(float(results.box.map50), 4),
            "map50_95": round(float(results.box.map), 4),
        }
        with self._lock:
            self.last_evaluation = metrics_dict
        return {
            "evaluated": True,
            "model_name": self.model_name,
            "metrics": metrics_dict,
        }

    def detect_props(self, frame, conf: float = 0.5, imgsz: int = 320, device: str = "cpu"):
        """Runs inference using the separate custom demonstration model if loaded."""
        with self._lock:
            model = self.model
            loaded = self.model_loaded

        if not loaded or model is None or frame is None:
            return []

        results = model.predict(
            frame,
            imgsz=imgsz,
            conf=conf,
            device=device,
            verbose=False,
        )
        detections = []
        if results and len(results) > 0:
            res = results[0]
            names = res.names or model.names
            boxes = res.boxes
            if boxes is not None and len(boxes) > 0:
                for box in boxes:
                    x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
                    cls_id = int(box.cls[0].item())
                    score = float(box.conf[0].item())
                    raw_label = str(names.get(cls_id, "marked demonstration prop"))
                    pct = round(score * 100.0, 1)
                    detections.append({
                        "class_id": cls_id,
                        "label": "Marked demonstration prop",
                        "raw_class": raw_label,
                        "confidence": round(score, 3),
                        "confidence_pct": pct,
                        "color": DEMO_PROP_COLOR_HEX,
                        "is_demo_prop": True,
                        "simulated_alert": True,
                        "bbox": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
                    })
        return detections

    def get_status(self) -> dict:
        dataset_report = self.validate_dataset()
        with self._lock:
            return {
                "custom_model_name": self.model_name,
                "custom_model_path": str(self.model_path),
                "custom_model_available": self.model_path.exists(),
                "custom_model_loaded": self.model_loaded,
                "custom_model_error": self.model_error,
                "last_evaluation": self.last_evaluation,
                "safety_note": (
                    "Educational harmless demonstration props only. Visual recognition does not confirm "
                    "explosive materials and never triggers physical actuators."
                ),
                **dataset_report,
            }


custom_prop_service = CustomPropService()
