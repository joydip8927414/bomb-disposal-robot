"""
Standalone dataset validation, training, and evaluation script for the
separate educational demonstration prop model (harmless classroom props only).

Never invents results if no valid dataset is present.
"""

import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

os.environ.setdefault("YOLO_CONFIG_DIR", str(Path(tempfile.gettempdir()) / "Ultralytics"))

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from dotenv import load_dotenv

load_dotenv(BASE_DIR / ".env")

from ultralytics import YOLO
from config import Config
from services.custom_prop_service import custom_prop_service


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate, train, and evaluate custom harmless demonstration prop model."
    )
    parser.add_argument("--validate-only", action="store_true", help="Validate dataset only without training")
    parser.add_argument("--eval-only", action="store_true", help="Evaluate existing custom model on val split")
    parser.add_argument("--epochs", type=int, default=30, help="Number of training epochs")
    args = parser.parse_args()

    validation = custom_prop_service.validate_dataset()
    print("=== Dataset Validation Report ===")
    print(json.dumps(validation, indent=2))

    if args.validate_only:
        return 0 if validation["dataset_ready"] else 1

    if args.eval_only:
        eval_report = custom_prop_service.evaluate_model()
        print("=== Evaluation Report ===")
        print(json.dumps(eval_report, indent=2))
        return 0 if eval_report["evaluated"] else 1

    if not validation["dataset_ready"]:
        print("\n[BLOCKED] Cannot train custom demonstration model because dataset requirements are missing:")
        for item in validation["missing_requirements"]:
            print(f"  - {item}")
        return 1

    data_yaml = Path(Config.DEMO_DATASET_DIR) / "data.yaml"
    print(f"\n[INFO] Starting YOLO26n fine-tuning on harmless props ({args.epochs} epochs)...")
    model = YOLO(Config.MODEL_PATH)
    results = model.train(
        data=str(data_yaml),
        epochs=args.epochs,
        imgsz=Config.INFERENCE_SIZE,
        device=Config.DEVICE,
        project=str(BASE_DIR / "runs"),
        name="demo_props",
        exist_ok=True,
    )

    best_weights = Path(results.save_dir) / "weights" / "best.pt"
    if best_weights.exists():
        dest = Path(Config.CUSTOM_MODEL_PATH)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(best_weights, dest)
        print(f"[OK] Saved custom demonstration model weights to: {dest}")

    eval_report = custom_prop_service.evaluate_model()
    print("\n=== Validation Metrics (Precision / Recall / mAP) ===")
    print(json.dumps(eval_report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
