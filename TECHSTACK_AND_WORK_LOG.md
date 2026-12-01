# Robotics Command Center — Tech Stack & Development Work Log

**Project Title:** Educational Remote-Inspection Rover & Manipulator Command Center  
**Repository Location:** `D:\Projects\4th yr prjct\`  
**Active Full-Stack Core:** `D:\Projects\4th yr prjct\robotic-car-controller\`  
**Last Updated:** November 28, 2026  
**Status:** Operational (React + Vite + Tailwind + Flask + OpenCV + YOLO26n + Kinematics Simulation)

---

## 1. Project Overview & Objective

This project is a modern, responsive, web-based robotics command and control console engineered for a college engineering exhibition. The system demonstrates:
1. **Holonomic 4-Wheel Mecanum Mobile Robotics:** Omnidirectional chassis navigation (strafe, diagonal, rotate).
2. **3-DOF Articulated Robotic Manipulator + Gripper:** Joint angle control with forward kinematics Cartesian positioning.
3. **Computer Vision (OpenCV):** Real-time contour detection and HUD targeting for harmless classroom test objects (markers, cups, cubes).
4. **Live Perception:** ESP32-CAM MJPEG video streaming with synthetic fallback test bench.
5. **Safety Isolation:** Simulated actuator decoupled environment for student lab demonstrations.

---

## 2. Complete Tech Stack Breakdown

### Frontend (Client-Side)
| Technology | Version | Purpose in this Project |
| :--- | :--- | :--- |
| **React.js** | `^18.3.1` | Component-driven user interface and reactive state tree |
| **Vite** | `^5.4.11` | High-speed frontend build tool and dev server (Port 5173) |
| **Tailwind CSS** | `^3.4.15` | Dark sci-fi Navy-950 theme, cyan neon glows, glassmorphic panels |
| **Lucide React** | `^0.460.0` | Professional modern iconography across all controls and indicators |
| **Axios** | `^1.7.7` | HTTP REST API client with standard timeout and error handling |
| **Socket.IO Client** | `^4.8.1` | Bi-directional WebSocket communication for sub-30ms telemetry |
| **Recharts** | `^2.13.3` | Real-time multi-metric streaming charts (Voltage, Current, RPM, Temp) |

### Backend (Server-Side)
| Technology | Version | Purpose in this Project 
| :--- | :--- | :--- |
| **Python** | `3.14.x` | Core backend runtime environment |
| **Flask** | `^3.1.3` | REST API routing and application server (Port 5000) |
| **Flask-SocketIO** | `^5.7.2` | Real-time event broadcasting and continuous telemetry emitter |
| **Flask-CORS** | `^6.0.5` | Cross-Origin Resource Sharing handling between 5173 and 5000 |
| **OpenCV (`cv2`)** | `5.1.0` | HSV color segmentation, morphology filters, HUD corner-bracket targeting |
| **NumPy** | `2.5.3` | Image array manipulation and matrix calculations |
| **SQLite3** | Native | Persistent database for activity logs and command audit trail |
| **python-dotenv** | `^1.2.4` | Environment variable management (`.env`) |

### Hardware & Embedded Layer
| Component | Bus / Spec | Role |
| :--- | :--- | :--- |
| **Main MCU: ESP32 DevKit V1** | 5V VIN / 3.3V Logic | Motor drivers & 4-servo arm controller (`firmware/main_esp32_all_in_one/`) |
| **Vision MCU: AI-Thinker ESP32-CAM**| 5V / 2.4GHz Wi-Fi | Wi-Fi Access Point host & MJPEG video server (`firmware/esp32_cam_all_in_one/`) |
| **Motor Drivers: 2x TB6612FNG** | 6.0V VM / 3.3V PWM | High-linearity dual H-bridge motor drivers (Front & Rear pairs) |
| **Chassis Wheels** | 4x Mecanum (45° rollers) | Holonomic omnidirectional mobility |
| **Arm Servos** | 1x MG996R + 2x MG90S + SG90 | Base Yaw, Shoulder Pitch, Elbow Pitch, Gripper Claw |
| **Power Source** | 3S LiPo (11.1V - 12.6V) | Step-down via XL4015 (6V), UBEC (5V), LM2596 (5V) |

---

## 3. What Has Been Implemented (Work Done)

### A. Full-Stack Command Center (`robotic-car-controller/`)
1. **Interactive Dashboard View:**
   - Live camera view with reticle, FPS counter, resolution badge, and OpenCV toggle.
   - Switchable actuator control panel: **Mecanum Drive** and **Robotic Arm**.
   - Real-time Recharts telemetry graphs for 3S LiPo voltage discharge and current load.
   - Live activity event table synchronized with SQLite.
2. **Omnidirectional Mecanum Motion Module:**
   - 9-direction D-Pad: Forward, Backward, Strafe Left, Strafe Right, 4 Diagonals, Yaw Left/Right, Stop.
   - Continuous touch/mouse **Virtual Joystick** with normalized 2D vector outputs.
   - Speed adjustment slider ($50 - 255$ PWM) with preset shortcuts ($25\%, 50\%, 75\%, 100\%$).
   - 4-wheel telemetry RPM monitor ($FL, FR, RL, RR$).
3. **3-DOF Robotic Manipulator Module:**
   - Sliders for Base Yaw ($0^\circ-180^\circ$), Shoulder Pitch ($0^\circ-180^\circ$), Elbow Pitch ($0^\circ-180^\circ$), and Gripper Claw ($0^\circ-90^\circ$).
   - Preset poses: *Home Rest, Ground Reach, Inspection Pose, High Reach, Carry Pose*.
   - Real-time Denavit-Hartenberg Forward Kinematics calculating $(X, Y, Z)$ end-effector position in cm.
4. **OpenCV Harmless Object Tracking:**
   - Pre-calibrated HSV filters for safe classroom objects:
     - Blue Plastic Marker ($100-130\text{ HSV}$)
     - Red Test Cube ($0-10\text{ HSV}$)
     - Green Plastic Cup ($40-80\text{ HSV}$)
     - Yellow Target Card ($20-35\text{ HSV}$)
   - Live HUD corner-bracket brackets, centroid crosshairs, and estimated distance readouts.
   - Mode switching: *Color Blobs, Canny Edge Detection, Raw Feed bypass*.
5. **Safety Failsafe & Emergency Stop (E-Stop):**
   - Red E-Stop button in the top navigation bar.
   - Instantly locks all 4 Mecanum wheels ($0\text{ RPM}$) and arm servos.
   - Engages full-screen flashing alarm overlay with one-click safety disengage button.
6. **Telemetry Analytics & Persistent Logging:**
   - Background thread in Flask broadcasting telemetry snapshots every 250 ms.
   - Recharts streaming curves: Voltage ($10.5\text{V}-12.6\text{V}$), Current ($0-3\text{A}$), Motor RPMs ($0-240$), MCU Temp ($30^\circ\text{C}-60^\circ\text{C}$).
   - SQLite database table `activity_logs` recording every operator command and alert.

---

## 4. Cleanup & Workspace Organization Completed

- **Removed:**
  - `web/` (Old static HTML/JS interface)
  - `start_test_interface.bat` (Legacy batch file)
  - `.qodo/` (IDE cache)
  - `__pycache__/` (Python bytecode files)
- **Created:**
  - `start_robotic_dashboard.bat` (Convenient 1-click launcher in the project root)
  - `robotic-car-controller/start_all.bat` (Direct full-stack launcher)
  - `robotic-car-controller/start_backend.bat` & `start_frontend.bat`
  - Complete documentation: `docs/architecture.md`, `docs/api_spec.md`, and `README.md`.

---

## 5. System Ports & Endpoints

| Service | Port | Local URL | Description |
| :--- | :--- | :--- | :--- |
| **Vite Frontend** | `5173` | `http://localhost:5173` | React web application |
| **Flask API & Socket.IO** | `5000` | `http://localhost:5000` | REST API and WebSocket gateway |
| **Health Check** | `5000` | `http://localhost:5000/api/health` | Service uptime and simulation status |
| **Camera Stream** | `5000` | `http://localhost:5000/api/camera/stream` | Multipart MJPEG stream |
| **ESP32-CAM Hardware** | `80` | `http://192.168.4.1/stream` | Direct Wi-Fi Access Point feed (when connected) |

---

## 6. How to Run the Project

### One-Click Launch (Recommended)
Double-click:
```
D:\Projects\4th yr prjct\start_robotic_dashboard.bat
```

### Manual Command Prompt Execution
**Backend (Terminal 1 — using Virtual Environment):**
```cmd
cd /d "D:\Projects\4th yr prjct\robotic-car-controller\backend"
venv\Scripts\activate
python app.py
```

**Frontend (Terminal 2):**
```cmd
cd /d "D:\Projects\4th yr prjct\robotic-car-controller\frontend"
npm run dev
```

---

## 7. Development Changelog & Work Log

| Date | Milestone / Action | Details | Status |
| :--- | :--- | :--- | :--- |
| **2026-11-26** | Project inspection & local batch setup | Inspected initial hardware pinouts, BOM, and firmware code. | Completed |
| **2026-11-27** | Full-Stack Architecture Decision | Formulated React + Vite + Tailwind + Flask + OpenCV architecture. | Completed |
| **2026-11-27** | Backend Implementation | Built Flask REST APIs, Socket.IO emitter, Mecanum & 3-DOF simulators, OpenCV service, and SQLite logger. | Completed |
| **2026-11-27** | Backend Automated Testing | Added `tests/test_api.py`. Verified all 7 unit tests pass with zero errors. | Completed |
| **2026-11-27** | Frontend Dashboard Build | Developed React components (CameraFeed, MovementControl, VirtualJoystick, RoboticArmControl, TelemetryCharts, SystemLogs, Modals). | Completed |
| **2026-11-27** | Production Build & Integration | Verified `npm run build` succeeds (2277 modules bundled). Verified live HTTP endpoints. | Completed |
| **2026-11-27** | Legacy Techstack Cleanup | Removed old `web/` folder, `.qodo/`, legacy `.bat` files, and organized root directory. | Completed |
| **2026-11-27** | Root 1-Click Launcher Created | Added `start_robotic_dashboard.bat` in root for instant startup. | Completed |
| **2026-11-27** | Techstack & Work Log MD Created | Added `TECHSTACK_AND_WORK_LOG.md` for project tracking. | Active / Continuously Updated |
| **2026-11-27** | Python Virtual Environment (`venv`) | Created `backend/venv`, installed `requirements.txt`, updated `.gitignore` and `.bat` launchers. | Completed |
| **2026-11-27** | Modular Backend Refactor & Pytest | Added application factory, `sockets/events.py`, `utils/exceptions.py`, restricted CORS, `/api/simulation/*` & `/api/camera/processed-stream`, and Pytest suite. | Completed |
| **2026-11-27** | ESP32-CAM + Ultralytics YOLO26n Integration | Installed `ultralytics 8.4.220` + `torch 2.15.0`, downloaded `yolo26n.pt`, built real MJPEG `CameraService` (no fake frames) & `DetectionService` (`320px`, `conf=0.5`, ordinary objects), added `scripts/test_camera.py`, updated dashboard to `#FFFFFF` / `#F7F8FA` / `#B6FF00` industrial theme, and verified 7/7 Pytest tests + Vite build. | Completed |
| **2026-11-27** | Camera Feed Aspect Ratio & Zoom Fix | Verified raw and YOLO26 streams both emit native `(240, 320, 3)` without backend cropping; updated `CameraFeed.jsx` to `aspect-video max-h-[60vh]` with `object-contain` and `DashboardPage.jsx` to `items-start` with fullscreen listener so complete frames render without distortion or oversizing. | Completed |
| **2026-11-28** | Multi-Class 80-COCO Upgrade & Demo Prop Workflow | Enabled all 80 standard COCO classes in `DetectionService` with consistent class colors (`Person #2563EB`, `Bottle #16A34A`, `Mobile phone #9333EA`, `Laptop #0891B2`, `Chair #EA580C`, `Backpack #CA8A04`, `Car #DB2777`, `Marked demonstration prop #EF4444`), added class-wise detection summary, created separate `custom_prop_service.py` + `datasets/demo_props/` + `scripts/train_demo_model.py`, enforced exact `object-fit: contain; object-position: center; transform: none` on camera stream, and verified full Pytest + Vite build. | Completed |
| **2026-11-28** | Camera ON/OFF, Preview Zoom, ESP32 Wide-View Guide & Theme/UI Upgrade | Added software Camera ON/OFF endpoints (`POST /api/camera/start`, `POST /api/camera/stop`, `POST /api/camera/settings/reset`) that release the stream socket and pause YOLO26 inference (`DISABLED` / `CONNECTING` / `CONNECTED` / `DISCONNECTED`), preview-only zoom (`50%`–`200%` + slider + optional wheel zoom + fullscreen), resolution (`QVGA`/`VGA`/`SVGA`) + JPEG quality settings, `docs/esp32_cam_firmware_guide.md`, Light/Dark/System themes (`rover-theme`) using CSS variables, `Inter` + `IBM Plex Mono` typography, standardized Lucide icons, and structured 4-section Settings page. | Completed |
| **2026-11-30** | Free-Tier Cloudflare Pages + Quick Tunnel Readiness | Added dynamic `backendConfig.js` resolver (`?api=` query deep-link + `localStorage` runtime override + Settings Tunnel URL switcher), fixed `socket.js` fallback to `VITE_API_URL` and dynamic socket rebinding in `RobotContext.jsx`, added `1.5s` MJPEG auto-recovery in `CameraFeed.jsx` for Cloudflare `~100–125s` stream resets, normalized multi-origin CORS in `backend/config.py`, added `public/_redirects`, `start_cloudflare_tunnel.bat`, and `docs/cloudflare_hosting_guide.md`. | Completed |

---

## 8. Planned Next Milestones

- [ ] **Physical Hardware Bridge Test:** When ready to test with physical ESP32, toggle `SIMULATION_MODE=False` in `.env` and verify UART packet bridge `<DIR:...>` and `<ARM:...>`.
- [ ] **Exhibition Video Recording:** Record a 2-minute demo video showing object tracking and Mecanum kinematics for project viva presentation.
- [ ] **Custom Object HSV Calibration Tool:** Add a live color-picker slider inside the Settings modal to dynamically tune OpenCV HSV ranges on the fly.
