# Educational Demonstration Prop Dataset

This folder holds user-provided images and YOLO bounding-box labels for **harmless, clearly marked classroom demonstration props** (for example: a red-taped cardboard box, labeled plastic bottle, or tagged educational marker).

> **Safety Notice:** This dataset workflow is strictly for educational demonstration props. Visual recognition never confirms real hazardous or explosive materials and never triggers physical rover movement or robotic arm actuation.

## Folder Structure

```text
demo_props/
├── data.yaml
├── images/
│   ├── train/   # Training images (.jpg, .png)
│   └── val/     # Validation images (.jpg, .png)
└── labels/
    ├── train/   # YOLO .txt label files matching train image stems
    └── val/     # YOLO .txt label files matching val image stems
```

Each `.txt` label file contains lines in YOLO format:
```text
<class_id> <x_center> <y_center> <width> <height>
```
where class `0` corresponds to `marked demonstration prop` and coordinates are normalized to `[0.0, 1.0]`.

## Validating, Training & Evaluating

```powershell
cd "D:\Projects\4th yr prjct\robotic-car-controller\backend"
.\venv\Scripts\python.exe scripts\train_demo_model.py --validate-only
.\venv\Scripts\python.exe scripts\train_demo_model.py --epochs 30
```
