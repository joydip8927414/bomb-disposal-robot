"""
Standalone OpenCV ESP32-CAM connectivity and streaming verification script.
Reads CAMERA_URL from backend/.env (or --url CLI argument).
Press 'Q' in the OpenCV window to exit cleanly.
"""

import argparse
import os
import sys
import time
from pathlib import Path

import cv2
import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def test_esp32_cam(camera_url: str, timeout: float = 5.0, headless: bool = False) -> int:
    print(f"[INFO] Testing ESP32-CAM stream at: {camera_url}")

    # 1. Verify HTTP accessibility first with bounded timeout
    try:
        resp = requests.get(camera_url, stream=True, timeout=timeout)
        resp.raise_for_status()
        content_type = resp.headers.get("Content-Type", "")
        print(f"[OK] HTTP connected (status={resp.status_code}, Content-Type={content_type})")
        resp.close()
    except requests.exceptions.ConnectTimeout as exc:
        print(f"[ERROR] Connection timed out after {timeout}s reaching {camera_url}: {exc}")
        _print_troubleshooting(camera_url)
        return 1
    except requests.exceptions.ConnectionError as exc:
        print(f"[ERROR] Network connection error for {camera_url}: {exc}")
        _print_troubleshooting(camera_url)
        return 1
    except requests.exceptions.RequestException as exc:
        print(f"[ERROR] HTTP request failed for {camera_url}: {exc}")
        _print_troubleshooting(camera_url)
        return 1

    # 2. OpenCV VideoCapture verification
    cap = cv2.VideoCapture(camera_url)
    if not cap.isOpened():
        print(f"[ERROR] OpenCV failed to open stream: {camera_url}")
        cap.release()
        _print_troubleshooting(camera_url)
        return 1

    window_name = "ESP32-CAM Raw Stream Test (Press Q to Quit)"
    frame_count = 0
    fps_start = time.time()
    measured_fps = 0.0

    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                print("[ERROR] Stream interrupted or failed to read frame.")
                return 1

            frame_count += 1
            h, w = frame.shape[:2]
            if frame_count == 1:
                print(f"[OK] First frame captured — Resolution: {w}x{h}")

            elapsed = time.time() - fps_start
            if elapsed >= 1.0:
                measured_fps = frame_count / elapsed
                print(f"[INFO] Streaming: {w}x{h} @ {measured_fps:.1f} FPS")
                frame_count = 0
                fps_start = time.time()

            if headless:
                if frame_count >= 5:
                    print("[OK] Headless capture verified successfully.")
                    break
                continue

            cv2.putText(
                frame,
                f"ESP32-CAM {w}x{h} | {measured_fps:.1f} FPS | Press Q to close",
                (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 255, 0),
                2,
                cv2.LINE_AA,
            )
            cv2.imshow(window_name, frame)
            if (cv2.waitKey(1) & 0xFF) in (ord("q"), ord("Q")):
                print("[INFO] Quit key pressed. Closing stream...")
                break
    finally:
        cap.release()
        if not headless:
            cv2.destroyAllWindows()
        print("[INFO] Camera resources released.")

    return 0


def _print_troubleshooting(camera_url: str):
    print("\n--- ESP32-CAM Troubleshooting Instructions ---")
    print(f"1. Verify ESP32-CAM is powered (stable 5V >= 1A) and connected to the same Wi-Fi.")
    print(f"2. Confirm IP & port in backend/.env -> CAMERA_URL={camera_url}")
    print("3. Open the ESP32-CAM serial monitor (115200 baud) to check its assigned IP address.")
    print("4. Test opening the URL directly in a browser or run: curl.exe -I " + camera_url)
    print("5. Ensure Windows Firewall / AP isolation is not blocking port 81.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test ESP32-CAM MJPEG stream with OpenCV")
    parser.add_argument("--url", default=os.getenv("CAMERA_URL", "http://10.214.228.107:81/stream"))
    parser.add_argument("--timeout", type=float, default=4.0)
    parser.add_argument("--headless", action="store_true", help="Exit after verifying 5 frames without GUI")
    args = parser.parse_args()
    sys.exit(test_esp32_cam(args.url, timeout=args.timeout, headless=args.headless))
