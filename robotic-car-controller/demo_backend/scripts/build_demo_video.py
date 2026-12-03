from pathlib import Path
import cv2
import numpy as np
import ultralytics


def _fit_letterbox(img: np.ndarray, target_w: int = 640, target_h: int = 480) -> np.ndarray:
    h, w = img.shape[:2]
    scale = min(target_w / w, target_h / h)
    nw, nh = int(w * scale), int(h * scale)
    resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
    canvas = np.full((target_h, target_w, 3), 24, dtype=np.uint8)
    x0 = (target_w - nw) // 2
    y0 = (target_h - nh) // 2
    canvas[y0 : y0 + nh, x0 : x0 + nw] = resized
    return canvas


def build_demo_video(output_path: Path, fps: float = 8.0) -> Path:
    """
    Generates a harmless prerecorded classroom/object demonstration MP4 loop
    from Ultralytics' bundled real COCO sample photography (no fake detections).
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    assets_dir = Path(ultralytics.__file__).resolve().parent / "assets"
    sources = []
    for name in ("bus.jpg", "zidane.jpg"):
        p = assets_dir / name
        if p.exists():
            img = cv2.imread(str(p))
            if img is not None:
                sources.append(img)

    if not sources:
        raise RuntimeError("No Ultralytics sample assets found to generate demo footage.")

    width, height = 640, 480
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))
    if not writer.isOpened():
        raise RuntimeError(f"Could not open VideoWriter for {output_path}")

    try:
        # 24 frames per image (3 seconds each at 8 fps) with subtle horizontal pan
        for src in sources:
            base = _fit_letterbox(src, width, height)
            for idx in range(24):
                shift = int((idx - 12) * 1.5)
                frame = np.roll(base, shift=shift, axis=1)
                if shift > 0:
                    frame[:, :shift] = 24
                elif shift < 0:
                    frame[:, shift:] = 24
                writer.write(frame)
    finally:
        writer.release()

    return output_path


if __name__ == "__main__":
    dest = Path(__file__).resolve().parent.parent / "media" / "classroom_demo.mp4"
    out = build_demo_video(dest)
    print(f"Generated harmless prerecorded demo clip: {out}")
