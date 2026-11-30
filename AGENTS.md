# AGENTS.md — Bomb Disposal Robot (Educational Remote-Inspection Rover & Command Center)

This file is the authoritative engineering context for AI coding agents working in this repository (`bomb-disposal-robot`). It reflects the **actual current codebase and hardware specifications** verified on disk.

---

## 1. Project Identity, Scope & Critical Safety Rules

- **Project Title:** Bomb Disposal Robot (4th-Year Capstone — Educational Remote-Inspection Rover & Manipulator Command Center)
- **Strict Safety Framing:** Despite the academic title, this is a **student-built educational prototype** strictly for remote visual inspection and harmless classroom object handling/detection (bottles, cups, markers, boxes, chairs, etc.). It is **never** certified, blast-shielded, or suitable for real explosives, IEDs, UXO, landmines, or hazardous materials.
- **Software/Actuator Isolation Invariant:** In the full-stack web dashboard (`robotic-car-controller/`), **all Mecanum drive and 3-DOF robotic arm commands remain strictly in mathematical simulation mode** (`SIMULATION_MODE=true`, `physical_actuators_connected=false`). Computer vision (YOLO26n / custom prop model) runs purely on live video frames and **must never** trigger physical actuators or claim real explosive detection.
- **Honest Status & Metrics Rule:**
  - `CameraService` **must never** fabricate synthetic/fake video frames when the ESP32-CAM is disabled or disconnected; `/api/camera/stream` and `/api/camera/processed-stream` must return HTTP `503`.
  - `CustomPropService` **must never** invent precision/recall/mAP metrics when `datasets/demo_props/` or `models/demo_props_yolo26n.pt` is missing.
  - `TelemetryService` explicitly separates `MEASURED` metrics (camera FPS, inference FPS/latency, resolution, detections, server uptime) from `SIMULATED` telemetry (3S LiPo voltage, current, thermal, wheel RPMs, odometry, arm FK).

---

## 2. Repository Layout (Actual On-Disk Structure)

```text
bomb-disposal-robot/
├── AGENTS.md                                  # This context guide
├── README.md                                  # Hardware/firmware overview (note: contains some legacy path refs; see §6)
├── TECHSTACK_AND_WORK_LOG.md                  # Full-stack changelog and work log
├── BOM.csv                                    # 22-item hardware Bill of Materials
├── Hardware_and_Pin_Map_Specification.pdf     # Authoritative 17-page electrical, power, kinematics & GPIO spec (v2.4)
├── Bomb_Disposal_Robot_Fresh_Project_Report.pdf
├── tests_and_troubleshooting.md               # 10-stage hardware commissioning plan & fault matrix
├── start_robotic_dashboard.bat                # Root Windows 1-click launcher -> calls robotic-car-controller/start_all.bat
├── diagrams/
│   ├── system_block_diagram.mmd               # Mermaid source of dual-ESP32 + quad-power architecture
│   ├── system_block_diagram.jpg
│   ├── circuit_diagram.jpg
│   ├── tinkercad_wiring_diagram.jpg
│   └── tinkercad_visual_render.jpg
├── firmware/
│   ├── main_esp32_all_in_one/
│   │   └── main_esp32_all_in_one.ino          # Main ESP32 DevKit V1 actuator firmware (2x TB6612FNG, 4 servos, ADC, failsafe, UART2)
│   ├── main_esp32_wheels_only/
│   │   └── main_esp32_wheels_only.ino         # Standalone ESP32 + 1x L298N Wi-Fi AP wheels-only controller (no servos/CAM)
│   └── esp32_cam_all_in_one/
│       └── esp32_cam_all_in_one.ino           # AI-Thinker ESP32-CAM firmware (AP/STA, MJPEG /stream, embedded web UI, UART0 bridge)
└── robotic-car-controller/                    # Active full-stack command center (React + Flask + OpenCV + YOLO26n + SQLite)
    ├── README.md
    ├── start_all.bat / start_backend.bat / start_frontend.bat
    ├── docs/
    │   ├── architecture.md
    │   ├── api_spec.md
    │   └── esp32_cam_firmware_guide.md
    ├── backend/
    │   ├── app.py                             # Flask + SocketIO app factory (`create_app`)
    │   ├── config.py                          # Env-backed `Config`
    │   ├── requirements.txt
    │   ├── .env.example
    │   ├── models/yolo26n.pt                  # Pretrained 80-class COCO YOLO26n weights (~5.5 MB, tracked in repo)
    │   ├── datasets/demo_props/               # Harmless custom prop dataset folder (`data.yaml`, `README.md`)
    │   ├── routes/                            # Blueprints: health, camera, telemetry, simulation (+ control_compat), logs
    │   ├── services/                          # camera_service, detection_service, custom_prop_service, simulation_service, telemetry_service, db_service
    │   ├── simulation/                        # car_simulator.py, arm_simulator.py
    │   ├── sockets/events.py                  # Socket.IO handlers & 250ms `telemetry_emitter`
    │   ├── utils/                             # exceptions.py, logger.py, validators.py
    │   ├── scripts/                           # test_camera.py, train_demo_model.py
    │   └── tests/test_api.py                  # Pytest suite (9 test functions)
    └── frontend/
        ├── package.json                       # React 18, Vite 5, Tailwind 3, Lucide, Axios, Socket.IO Client, Recharts
        ├── vite.config.js                     # Dev port 5173 + `/api` & `/socket.io` proxy to localhost:5000
        ├── tailwind.config.js                 # `darkMode: ['selector', '[data-theme="dark"]']`, Inter + IBM Plex Mono, `#B6FF00` accent
        ├── index.html                         # Early `rover-theme` script avoiding flash of wrong theme
        └── src/
            ├── App.jsx / main.jsx / index.css
            ├── context/RobotContext.jsx       # Central React Context (REST + Socket.IO + theme + zoom + telemetry)
            ├── services/api.js & socket.js
            ├── components/                    # CameraFeed, Navbar, Sidebar, MovementControl, VirtualJoystick, RoboticArmControl, TelemetryCharts, SystemLogs, SettingsModal, EmergencyStopModal
            └── pages/                         # DashboardPage, CameraPage, SimulationPage, AnalyticsPage, LogsPage, SettingsPage
```

---

## 3. Hardware & Firmware Architecture (`firmware/`, `Hardware_and_Pin_Map_Specification.pdf`)

### 3.1 Dual-ESP32 Topology & Inter-Board UART Protocol
- **AI-Thinker ESP32-CAM (`firmware/esp32_cam_all_in_one/esp32_cam_all_in_one.ino`):**
  - Wi-Fi AP (`ROVER-INSPECTION-AP` / `rover1234` at `192.168.4.1`, or Station fallback via `#define WIFI_MODE_AP`).
  - Uses OV2640 (`FRAMESIZE_VGA` 640×480 with PSRAM, `jpeg_quality=12`, `fb_count=2`; falls back to `QVGA` if no PSRAM).
  - Runs `esp_http_server` on port `80` with routes: `/`, `/stream` (MJPEG), `/cmd?dir=&spd=`, `/arm?base=&shoulder=&elbow=&grip=`, `/preset?id=`, `/stop`, `/status`.
  - Flash LED (`GPIO 4`) is forced `LOW` to prevent thermal stress/brownouts. `GPIO 16` on ESP32-CAM is internal PSRAM CS and **strictly forbidden**.
  - **UART0 (`115200` 8N1):** `U0TXD (GPIO 1)` → Main ESP32 `GPIO 16 (RX2)`; `U0RXD (GPIO 3)` ← Main ESP32 `GPIO 17 (TX2)` (+ common star GND). *Must disconnect UART jumpers and ground `GPIO 0` when flashing via FTDI.*
- **Main ESP32 DevKit V1 30-Pin (`firmware/main_esp32_all_in_one/main_esp32_all_in_one.ino`):**
  - Auto-adapts LEDC APIs for Arduino-ESP32 Core 2.x (`ledcSetup`/`ledcAttachPin`) and Core 3.x (`ledcAttach`/`ledcWrite`).
  - **2-Pin Dual-PWM Motor Mode:** `PWMA` and `PWMB` on both Toshiba TB6612FNG breakouts are hardwired to `3.3V`. Motors run at `20 kHz` 8-bit PWM with deadband `< 15`. Shared `STBY` (`GPIO 23`) boots `LOW` until first command.
  - **Watchdog Failsafe:** `FAILSAFE_TIMEOUT_MS = 500` stops all motors (`emergencyStopMotors()`) and lights `PIN_STATUS_LED` (`GPIO 2`) solid if UART packets cease.
  - **Framed Protocol (`<PAYLOAD*XX>\n` where `XX` is hex XOR checksum of `PAYLOAD`):**
    - Inbound: `DIR:<code:F|B|L|R|Q|E|Z|C|J|K|S>,<spd>`, `DRV:<vx>,<vy>,<w>`, `ARM:<base>,<sh>,<el>,<gr>`, `PST:<0..3>`, `STP:0`. Also supports legacy CSV lines (`MoveCar,`, `Speed,`, `Pan,`, `Tilt,`).
    - Outbound (4 Hz): `<TLM:<batt_mv>,<flags>,<base>,<sh>,<el>,<gr>*XX>\n`.

### 3.2 Conflict-Checked Main ESP32 Pin Map (30-Pin DevKit V1)
- **Front TB6612FNG (6.0V `VM`, 3.3V `VCC`):** FL `GPIO 25` (`IN1`) / `26` (`IN2`), FR `GPIO 27` (`IN1`) / `14` (`IN2`), `STBY` `GPIO 23`.
- **Rear TB6612FNG (6.0V `VM`, 3.3V `VCC`):** RL `GPIO 18` (`IN1`) / `19` (`IN2`), RR `GPIO 32` (`IN1`) / `33` (`IN2`), `STBY` `GPIO 23`.
- **4 Servos (50 Hz 14-bit LEDC, powered from 5.0V Servo UBEC — NEVER from ESP32 pins):**
  - Base Yaw (MG90S): `GPIO 13` (`0°–180°`, init `90°`)
  - Shoulder Pitch (MG996R): `GPIO 4` (`15°–165°`, init `90°`)
  - Elbow Pitch (MG90S): `GPIO 21` (`0°–180°`, init `45°`)
  - Gripper Claw (SG90/MG90S): `GPIO 22` (`0°–80°`, init `0°`)
  - Slew-rate ramped at `2.5°` per `20 ms` tick (`5.0°` for gripper).
- **UART2 & Telemetry:** RX2 `GPIO 16`, TX2 `GPIO 17`, Status LED `GPIO 2`, Battery ADC `GPIO 34` (input-only ADC1 via `100k/20k` divider, `VDIV_MULTIPLIER = 6.00`, warning `< 10.50V`, critical `< 9.90V`).
- **Avoided Pins:** `GPIO 6–11` (SPI flash), `GPIO 12` (MTDI flash voltage strap), `GPIO 15` (MTDO boot log PWM), `GPIO 35/36/39` (input-only).
- **Power & Mechanics:** Quad-domain isolated power from 3S LiPo (`11.1V–12.6V`) via 10A fuse & 10A master switch → Buck #1 XL4015 (`6.0V` Motors), Buck #2 UBEC (`5.0V` Servos), Buck #3 LM2596 (`5.05V` Logic) + central Star Ground + Mecanum wheels in **O-configuration** (`FL \`, `FR /`, `RL /`, `RR \`).

### 3.3 Standalone Wheels-Only L298N Firmware (`firmware/main_esp32_wheels_only/main_esp32_wheels_only.ino`)
- **Purpose & Target:** Simplified standalone Wi-Fi drive sketch for **Classic ESP32 DevKit V1 (30-Pin)** + **1× L298N Dual H-Bridge** (no servos, no ESP32-CAM, no UART2 link). Compatible with Arduino-ESP32 Core `2.x`, `3.x`, and `4.0.0` (uses `analogWrite` + `WiFi.h` + `esp_http_server.h`).
- **L298N Pinout & Power (remove `ENA` & `ENB` jumper caps first):**
  - **Left Motors (OUT1/OUT2 = FL + RL in parallel):** `ENA = GPIO 32`, `IN1 = GPIO 25`, `IN2 = GPIO 26`.
  - **Right Motors (OUT3/OUT4 = FR + RR in parallel):** `ENB = GPIO 33`, `IN3 = GPIO 27`, `IN4 = GPIO 14`.
  - **Power & Telemetry:** L298N `12V/VMS` fed by `7.4V` 2S battery (keep `5V-EN` jumper ON, leave L298N `5V` pin open); dedicated `LM2596 5.0V` → ESP32 `VIN`; `PIN_BATT_ADC = GPIO 34` (`100k/20k` divider, `VDIV_MULTIPLIER = 6.00`, initialized to `7.4f`, sampled at `2 Hz`); `PIN_STATUS_LED = GPIO 2` (`HIGH` while driving, `LOW` when stopped).
- **Wi-Fi AP & Web Controller:**
  - Broadcasts AP SSID `ROVER-WIFI` / `rover1234` at `http://192.168.4.1` (`WiFi.setSleep(false)`).
  - Async multi-socket `esp_http_server` on port `80` (`/` embedded HTML5 D-pad with Hold-to-Move / Tap-to-Move toggle, speed slider `110–255` + presets `145/200/255`, `WASD`/Arrow/`Space` keys; `/cmd?dir=<F|B|L|R|S>&spd=<0..255>`; `/status` returning `{"batt":<V>,"dir":"<char>"}`).
- **Drive Behavior & Failsafe:**
  - Tank/differential steering (no Mecanum strafe/diagonal), `20 ms` soft-start PWM ramp (`RAMP_STEP_PWM = 30`, instant stop, deadband `< 15`), `TURN_SPEED_RATIO = 0.85` (min `130`), `INVERT_LEFT_MOTOR` / `INVERT_RIGHT_MOTOR`, and `LEFT_SPEED_TRIM` / `RIGHT_SPEED_TRIM`. Note: `'L'` sets `left=+turnSpd, right=-turnSpd` and `'R'` sets `left=-turnSpd, right=+turnSpd` (explicitly swapped in firmware to match physical chassis wiring).
  - `FAILSAFE_TIMEOUT_MS = 1500` auto-stops motors if Wi-Fi heartbeats (`250 ms` while held) cease; also accepts single-char USB Serial commands (`F`, `B`, `L`, `R`, `S` @ `115200` baud, disabling Wi-Fi watchdog while `manualSerialMode` is active).

---

## 4. Full-Stack Command Center (`robotic-car-controller/`)

### 4.1 Backend (`robotic-car-controller/backend/`)
- **Entry & Factory (`app.py`):** `create_app(start_workers=True, load_yolo=True)` initializes CORS (restricted to `Config.CORS_ORIGINS`, default `http://localhost:5173` and `http://127.0.0.1:5173`), blueprints, centralized JSON error handlers (`utils/exceptions.py`), Socket.IO (`async_mode="threading"`), SQLite (`init_db()`), and background threads (`camera_service`, `detection_service`, `telemetry_emitter`).
- **Configuration (`config.py` / `.env.example`):**
  - `HOST=127.0.0.1`, `PORT=5000`, `FRONTEND_URL=http://localhost:5173`
  - `CAMERA_URL=http://10.214.228.107:81/stream`, `CAMERA_CONNECT_TIMEOUT=3.0`, `CAMERA_READ_TIMEOUT=5.0`, `CAMERA_RECONNECT_INTERVAL=3.0`, `JPEG_QUALITY=75`
  - `MODEL_PATH=yolo26n.pt` (resolved under `backend/models/` if present), `CUSTOM_MODEL_PATH=demo_props_yolo26n.pt`, `DETECTION_CONFIDENCE=0.5`, `INFERENCE_SIZE=320`, `DEVICE=cpu`, `SIMULATION_MODE=true`, `TELEMETRY_INTERVAL_MS=250`
- **Services:**
  - `camera_service.py`: Single `ESP32CamCapture` daemon thread streaming JPEG frames by `\xff\xd8`..`\xff\xd9` markers, latest-frame-only (`_latest_frame`, `_frame_seq`), software power toggle (`enable()` / `disable()`), best-effort `/control` hardware HTTP requests (`framesize`: `QVGA=5`, `VGA=8`, `SVGA=9`; `quality`: mapped `63..10`). Connection states: `DISABLED`, `CONNECTING`, `CONNECTED`, `DISCONNECTED`, `ERROR`.
  - `detection_service.py`: Single `YOLO26Inference` daemon thread running `ultralytics.YOLO` across all 80 COCO classes. Preserves exact raw frame dimensions (no backend crop/zoom). Deterministic colors (`CLASS_COLOR_OVERRIDES`: `person #2563EB`, `bottle #16A34A`, `cell phone`/`mobile phone #9333EA`, `laptop #0891B2`, `chair #EA580C`, `backpack #CA8A04`, `car #DB2777`, `marked demonstration prop #EF4444`; `FALLBACK_PALETTE` for other classes). Aliases `cell phone` → `Mobile phone`. Supports `model_mode` in `('pretrained', 'custom', 'combined')`.
  - `custom_prop_service.py`: Validates `backend/datasets/demo_props/` (`data.yaml`, `images/{train,val}`, `labels/{train,val}` YOLO `.txt` pairs) and manages separate `demo_props_yolo26n.pt` training/evaluation (`scripts/train_demo_model.py`). Emits `simulated_demo_alerts` only when a custom prop is detected.
  - `simulation_service.py` + `simulation/car_simulator.py` + `simulation/arm_simulator.py`:
    - `CarSimulator`: 11 discrete directions (`forward`, `backward`, `left`, `right`, `forward_left`, `forward_right`, `backward_left`, `backward_right`, `rotate_left`, `rotate_right`, `stop`), joystick vector `(x, y)` with `0.08` deadzone, odometry (`x`, `y`, `heading`), `emergency_stop`.
    - `RoboticArmSimulator`: Joints `base` (`0–180`), `shoulder` (`0–180`), `elbow` (`0–180`), `gripper` (`0–90`); links `L1=12`, `L2=10`, `L3=8`, `base_height=6` cm; presets `home`, `ground_pickup`, `inspection`, `high_reach`, `carry`; computes 3D FK `(x, y, z, reach_cm)`.
  - `db_service.py`: SQLite `instance/robot_logs.db` table `activity_logs` (max query `limit` 1–500).
- **REST Endpoints:**
  - `GET /api/health`, `GET /api/system/status`
  - `GET /api/camera/status`, `POST /api/camera/start`, `POST /api/camera/stop`, `GET /api/camera/stream`, `GET /api/camera/processed-stream`, `GET /api/camera/detections`, `GET /api/camera/metrics`, `GET /api/camera/dataset/status`, `POST /api/camera/model-mode`, `GET /api/camera/snapshot?processed=true`, `POST /api/camera/reconnect`, `POST /api/camera/settings`, `POST /api/camera/settings/reset`
  - `GET /api/telemetry`, `GET /api/telemetry/current`, `GET /api/telemetry/history`
  - `GET /api/simulation/status`, `POST /api/simulation/control`, `POST /api/simulation/stop` (+ legacy `/api/control/{car,joystick,arm,arm/preset,emergency-stop,state}`)
  - `GET/POST/DELETE /api/logs`
- **Socket.IO Events (`sockets/events.py`):**
  - Server → Client: `connection_status`, `telemetry_update` (250 ms), `camera_status_update`, `camera_metrics_update`, `camera_detections_update`, `logs_update`, `car_state_update`, `arm_state_update`, `emergency_stop_alert`, `error_event`.
  - Client → Server: `cmd_car_move`, `cmd_joystick`, `cmd_arm_move`, `cmd_emergency_stop`, `cmd_reset_emergency`.

### 4.2 Frontend (`robotic-car-controller/frontend/`)
- **Stack:** React `18.3.1`, Vite `5.4.11` (port `5173`, proxies `/api` & `/socket.io` to `http://localhost:5000`), Tailwind CSS `3.4.15`, Lucide React `0.460.0`, Axios `1.7.7`, Socket.IO Client `4.8.1`, Recharts `2.13.3`.
- **Design System (`index.css`, `tailwind.config.js`):**
  - CSS variables for Light (`#F7F8FA` / `#FFFFFF` / `#111827`) and Dark (`#101113` / `#191B1E` / `#F4F4F5`) themes, switched via `data-theme` (`localStorage` key `rover-theme`: `light` | `dark` | `system`).
  - Accent `#B6FF00` (hover `#A3E600`), Danger `#EF4444`, typography `Inter` + `IBM Plex Mono`.
- **State & Views:**
  - `RobotContext.jsx` manages REST polling (every 4s via `refreshCameraAndHealth`), Socket.IO subscriptions, theme, `previewZoom`/`defaultZoom` (`[50, 75, 100, 125, 150, 200]`, key `rover-default-zoom`), camera controls, and simulated actuator actions.
  - `CameraFeed.jsx` renders `<img src=...>` with `objectFit: 'contain'`, `objectPosition: 'center'`, CSS preview-only `scale()` zoom (`50%–200%`), optional mouse-wheel zoom, fullscreen, RAW/AI toggle, Cam ON/OFF, resolution dropdown, metrics strip, and color-coded class summary + detections.
  - Pages in `App.jsx`: `DashboardPage`, `CameraPage`, `SimulationPage` (2D HTML5 Canvas rover arena + FK matrix), `AnalyticsPage`, `LogsPage`, `SettingsPage` (Appearance, Camera, Computer Vision, System + Reset).

---

## 5. Development, Setup & Verification Commands

> **Current Checkout Note:** On a fresh clone, `robotic-car-controller/backend/venv/`, `robotic-car-controller/backend/.env`, and `robotic-car-controller/frontend/node_modules/` do **not** exist yet. Create `.env` from `.env.example` and install dependencies before running tests or servers.

### Backend (Windows PowerShell)
```powershell
cd robotic-car-controller\backend
copy .env.example .env
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m pytest tests -v
.\venv\Scripts\python.exe app.py
```
- **Standalone camera test:** `.\venv\Scripts\python.exe scripts\test_camera.py` (supports `--url`, `--timeout`, `--headless`).
- **Custom demo prop validation/training:** `.\venv\Scripts\python.exe scripts\train_demo_model.py --validate-only` (or `--epochs 30`, `--eval-only`).
- **Tests (`tests/test_api.py`):** 9 tests covering health/80 COCO classes, exact hex/BGR class color mappings, real image (`ultralytics/assets/bus.jpg`) zero-crop multi-class inference, honest missing dataset validation + 400 on unavailable `combined` mode, 503 on disconnected camera, live mock HTTP MJPEG stream ingestion, telemetry/simulation/CORS/Socket.IO, camera ON/OFF toggle, and settings validation/reset.

### Frontend (Windows PowerShell)
```powershell
cd robotic-car-controller\frontend
copy .env.example .env
npm install
npm run dev       # http://localhost:5173
npm run build     # Production bundle check
```

### Launchers
- Root `start_robotic_dashboard.bat` delegates to `robotic-car-controller\start_all.bat`, which spawns `start_backend.bat` (port `5000`) and `start_frontend.bat` (port `5173`) and opens the browser.

---

## 6. Known Discrepancies, Quirks & Gotchas

1. **Outdated Path References in Legacy Docs:**
   - Root `README.md` and `tests_and_troubleshooting.md` reference `pin_map.md`, `hardware.md`, `web/`, `start_test_interface.bat`, `firmware/main_esp32/main_esp32.ino`, `firmware/esp32_cam/esp32_cam.ino`, and `config.h` — those files were consolidated into `Hardware_and_Pin_Map_Specification.pdf`, `firmware/main_esp32_all_in_one/main_esp32_all_in_one.ino`, `firmware/esp32_cam_all_in_one/esp32_cam_all_in_one.ino`, and `robotic-car-controller/`.
   - `robotic-car-controller/docs/architecture.md` still mentions `OpenCVService` (HSV/Canny) and synthetic camera fallback; the actual backend uses `DetectionService` (YOLO26n) and strict real-MJPEG `CameraService` (HTTP 503 when offline).
   - `TECHSTACK_AND_WORK_LOG.md` and `robotic-car-controller/README.md` reference `D:\Projects\4th yr prjct\` from an earlier machine path.
2. **Hardcoded Fallback in `start_backend.bat`:** If `venv\Scripts\python.exe` is missing, `robotic-car-controller/start_backend.bat` falls back to `C:\Users\joydi\AppData\Local\Python\bin\python.exe`. Always create `backend\venv` on the active machine.
3. **ESP32-CAM Port/Endpoint Differences:**
   - `firmware/esp32_cam_all_in_one/esp32_cam_all_in_one.ino` serves `/stream` on **port 80** (`192.168.4.1`) and does **not** implement `/control`.
   - `backend/.env.example` defaults `CAMERA_URL=http://10.214.228.107:81/stream` (matching Arduino's `CameraWebServer` example, where stream is on `:81/stream` and `/control` is on `:80`). `CameraService.apply_hardware_config()` issues best-effort 2s-timeout GETs to `http://<host>/control` and handles failures non-fatally.
4. **Firmware vs. Simulator Parameter Differences (Do Not Mix Blindly):**
   - **Arm Limits & Presets:** Firmware (`main_esp32_all_in_one.ino`) enforces `shoulder: 15–165°`, `gripper: 0–80°`, and numeric presets `0–3` (Stow, Inspect, Floor Reach, Carry). Backend (`validators.py`, `arm_simulator.py`) enforces `shoulder: 0–180°`, `gripper: 0–90°`, and named presets `home`, `ground_pickup`, `inspection`, `high_reach`, `carry`.
   - **Mecanum Sign Conventions:** Firmware uses `fl = vx + vy - w`, `fr = vx - vy + w`, `rl = vx - vy - w`, `rr = vx + vy + w` (`vy > 0` = strafe right). In `car_simulator.py`, `set_direction("left")` / `set_direction("right")` matches O-configuration wheel directions (`right`: `FL +, FR -, RL -, RR +`), whereas `set_joystick(x, y)` currently computes `fl = (vx - vy) * norm_speed` and `fr = (vx + vy) * norm_speed`. Preserve existing behavior unless explicitly refactoring kinematics and tests together.
5. **Dual Control Routes:** Backend exposes both `/api/simulation/*` (used by current `frontend/src/services/api.js`) and `/api/control/*` (`control_compat_bp` legacy compatibility). Note that `/api/simulation/control` explicitly blocks commands with HTTP `409` (`SimulationLockedError`) when `emergency_stop` is active, whereas `compat_car` / `compat_joystick` rely on `car_sim` returning unchanged state and `compat_arm` does not check `emergency_stop`.
6. **Inference Thread Safety & Performance:** `DetectionService` skips intermediate frames (`seq == last_seq` / latest-frame-only) and defaults to `imgsz=320`, `device=cpu`. Never block Flask routes or Socket.IO handlers with synchronous `model.predict()` calls.
7. **Dual Hardware Driver Variants in `firmware/`:** `main_esp32_all_in_one.ino` targets the full 2× TB6612FNG + 4-servo + 3S LiPo + ESP32-CAM UART2 architecture (`ROVER-INSPECTION-AP`), whereas `main_esp32_wheels_only.ino` targets a standalone 1× L298N + 2S (`7.4V`) wheels-only setup hosting its own `ROVER-WIFI` AP (`192.168.4.1`) with different GPIO assignments (`32/33` for `ENA/ENB`, `25/26/27/14` for `IN1..IN4`). Never mix pin maps, motor driver wiring, or battery specs between the two sketches.
