# Robotics Command Center — ESP32-CAM + YOLO26 Dashboard

Real-time web robotics console built with **React + Vite + Tailwind CSS**, **Python Flask + Flask-SocketIO**, **OpenCV**, and **Ultralytics YOLO26n (`yolo26n.pt`)** for live ESP32-CAM video inspection and ordinary classroom object detection, paired with simulated Mecanum drive and 3-DOF robotic arm controls.

---

## 1. Key Features

- **Live ESP32-CAM MJPEG Ingestion (`CameraService`):**
  - Single shared background capture thread reading `CAMERA_URL` (`http://10.214.228.107:81/stream`).
  - Zero-buffer latest-frame storage, bounded connection/read timeouts, automatic reconnection, and real FPS/resolution measurement.
  - Strictly honest status: never generates fake video frames when the ESP32-CAM is offline.
- **YOLO26n Real-Time Object Detection (`DetectionService`):**
  - Loads official `yolo26n.pt` weights once on startup (`imgsz=320`, `conf=0.5`, `device=cpu`, optional CUDA).
  - Separate inference thread with frame skipping so capture and AI inference never block each other or Flask routes.
  - Restricted to ordinary classroom objects (bottles, cups, chairs, books, vases, potted plants, laptops, keyboards, etc.).
- **Industrial White & Neon-Green Dashboard (`#FFFFFF` / `#F7F8FA` / `#B6FF00`):**
  - Raw stream (`GET /api/camera/stream`) and YOLO26-annotated stream (`GET /api/camera/processed-stream`) via HTML `<img>`.
  - Live connection indicator, loading/disconnected states, Reconnect button, Fullscreen preview, and Detection Results panel.
  - Actual measured camera FPS, inference FPS, inference latency (`ms`), resolution, active model name, and detected count.
- **Simulation Isolation:**
  - Mecanum drive and 3-DOF arm remain strictly in mathematical simulation mode, independent of computer vision.

---

## 2. Windows PowerShell Setup & Startup

### Backend Setup & Launch
```powershell
cd "D:\Projects\4th yr prjct\robotic-car-controller\backend"
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest tests -v
python app.py
```
*(If PowerShell script execution policy blocks `Activate.ps1`, run directly with `.\venv\Scripts\python.exe app.py`.)*

### Frontend Setup & Launch (Second PowerShell Window)
```powershell
cd "D:\Projects\4th yr prjct\robotic-car-controller\frontend"
npm install
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## 3. Testing ESP32-CAM Connectivity Standalone
```powershell
cd "D:\Projects\4th yr prjct\robotic-car-controller\backend"
.\venv\Scripts\python.exe scripts\test_camera.py
```
Press **`Q`** in the OpenCV preview window to close and release resources cleanly.

---

## 4. Troubleshooting

| Issue | Resolution |
| :--- | :--- |
| **ESP32-CAM Disconnected / Timeout** | Confirm the ESP32-CAM is powered (5V >= 1A), connected to the same Wi-Fi subnet, and `CAMERA_URL` in `backend/.env` matches its serial monitor IP (`http://10.214.228.107:81/stream`). Test with `curl.exe -I http://10.214.228.107:81/stream`. |
| **PowerShell `Activate.ps1` ExecutionPolicy error** | Invoke `.\venv\Scripts\python.exe` directly or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. |
| **Low FPS on CPU** | Keep `INFERENCE_SIZE=320` in `backend/.env` or switch `DEVICE=cuda` if an NVIDIA GPU is available. |
| **CORS Blocked** | Ensure `FRONTEND_URL=http://localhost:5173` in `backend/.env` matches the browser URL. |
