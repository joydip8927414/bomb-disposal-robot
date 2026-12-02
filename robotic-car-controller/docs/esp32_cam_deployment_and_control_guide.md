# ESP32-CAM Implementation, Deployed Dashboard Integration & Robot Control Guide

This guide documents how to wire and deploy the **AI-Thinker ESP32-CAM**, connect it cleanly to a **deployed web dashboard**, and control the **4-wheel Mecanum rover** and **3-DOF robotic arm + gripper** using the existing hardware, firmware, and backend in this repository.

> [!IMPORTANT]
> **Safety & Simulation Isolation Notice**
> - This is an educational remote-inspection prototype for harmless classroom demonstration objects only — **not** certified for explosives or hazardous materials.
> - In the current Flask backend (`robotic-car-controller/backend/services/simulation_service.py`), all dashboard drive, joystick, and arm commands operate in **software simulation mode only** (`simulation_only: true`, `physical_actuators_connected: false`).
> - Do **not** couple YOLO26 visual detections directly to autonomous chassis movement or robotic arm actuation.

---

## 1. Implementing the ESP32-CAM on the Robot

### 1.1 Hardware Architecture (Dual-ESP32 Split)
The rover separates **vision + Wi-Fi networking** from **real-time motor/servo PWM control** across two boards:

1. **Vision & Wi-Fi MCU — AI-Thinker ESP32-CAM (OV2640 + 4MB PSRAM):**
   - Captures JPEG frames (`FRAMESIZE_VGA` `640x480` with PSRAM, or `FRAMESIZE_QVGA` `320x240` fallback) and serves an MJPEG stream at `/stream`.
   - Hosts Wi-Fi in either Access Point (`AP`) or Station (`STA`) router mode.
   - Exchanges framed XOR-checksummed serial packets with the actuator controller over hardware UART (`115200` baud).
2. **Actuator MCU — Main ESP32 DevKit V1 (30-Pin):**
   - Drives 4x geared TT Mecanum wheels via 2x `TB6612FNG` dual H-bridge drivers.
   - Drives 4x servos (Base, Shoulder, Elbow, Gripper) with `50 Hz` LEDC PWM and slew-rate ramping (`2.5°` per `20 ms` tick).
   - Monitors 3S LiPo battery voltage on `GPIO 34` (`100k / 20k` resistor divider).
   - Enforces a **`500 ms` failsafe watchdog** that cuts all motors if command heartbeats drop.

### 1.2 Power & Decoupling Wiring (Mandatory for Reliable Video)
Wi-Fi bursts and servo stalls cause voltage dips that reboot the ESP32-CAM ("Brownout detector was triggered") if rails are shared poorly:

- **Main Battery:** 3S LiPo (`11.1V–12.6V`) via `10A` toggle switch and `10A` blade fuse (`BOM.csv`).
- **Motor Rail (`6.0V`):** `XL4015 5A` buck converter -> both `TB6612FNG` `VM` pins + `2x 470uF 25V` low-ESR capacitors.
- **Servo Rail (`5.0V`):** Dedicated `5V 3A UBEC` -> servo `V+` rail + `1000uF 16V` low-ESR capacitor.
- **Logic Rail (`5.05V`):** Dedicated `LM2596` buck converter -> Main ESP32 `VIN` + ESP32-CAM `5V` pin, with a **`470uF 16V` capacitor** right at the ESP32-CAM `5V`/`GND` header.
- **Common Ground:** Tie `GND` together across battery negative, buck converters, Main ESP32, `TB6612FNG`, servos, and ESP32-CAM.

### 1.3 Inter-Board UART & Flashing Pins
| ESP32-CAM Pin | Connects To (Main ESP32 DevKit V1) | Purpose |
| :--- | :--- | :--- |
| `U0TX` (`GPIO 1`) | `GPIO 16` (`RX2`) | Drive, Arm, Preset, and E-Stop commands (`ESP32-CAM -> Main`) |
| `U0RX` (`GPIO 3`) | `GPIO 17` (`TX2`) | Battery & joint telemetry (`Main -> ESP32-CAM`) |
| `GND` | `GND` | Shared serial reference |
| `5V` | `LM2596 5.05V Out` | Clean logic supply |

> [!WARNING]
> Disconnect the `U0TX`/`U0RX` jumpers to the Main ESP32 before flashing `firmware/esp32_cam_all_in_one/esp32_cam_all_in_one.ino` (`GPIO 0` tied to `GND` during upload, then remove `GPIO 0` jumper and press `RST` to run). Also keep onboard `FLASH_LED_PIN` (`GPIO 4`) `LOW` during continuous streaming to prevent thermal throttling.

### 1.4 Wi-Fi Configuration (`esp32_cam_all_in_one.ino`)
In `firmware/esp32_cam_all_in_one/esp32_cam_all_in_one.ino`:
- **Option A — Station Mode (Recommended for Dashboard + Internet/LAN):**
  Set `#define WIFI_MODE_AP false` and configure `STA_SSID` / `STA_PASSWORD` to your lab router. Check the Serial Monitor (or router DHCP leases) for the assigned IP (for example `10.214.228.107`).
- **Option B — Standalone Hotspot (`AP` Mode):**
  Set `#define WIFI_MODE_AP true` to broadcast `"ROVER-INSPECTION-AP"` at `192.168.4.1` (password `rover1234`) when no external Wi-Fi router is present.
- **Physical Mounting & Lens:**
  Mount the ESP32-CAM `12–18 cm` above the chassis deck angled `10°–15°` downward, away from motor power wires. Use an `OV2640` `120°–160°` M12 wide-angle lens if a wider physical FOV is required (dashboard zoom-out scales preview pixels only and cannot widen the physical lens FOV).

---

## 2. Connecting ESP32-CAM Properly to a Deployed Website Dashboard

### 2.1 Why a Cloud Frontend Cannot Pull Directly From `192.168.x.x` or `10.x.x.x`
If you deploy the React frontend (`robotic-car-controller/frontend`) to a public HTTPS host (such as Cloudflare Workers Static Assets), two browser/network constraints apply:
1. **LAN / NAT Isolation:** The ESP32-CAM sits behind a local Wi-Fi router (`http://10.214.228.107:81/stream` or `192.168.4.1/stream`). A remote cloud server or external browser cannot directly reach a private RFC1918 IP.
2. **Mixed-Content Blocking:** Modern browsers block `http://` video streams, REST calls, and `ws://` Socket.IO connections inside an `https://` page.

### 2.2 Recommended Deployment Topology
Run the **React UI on HTTPS**, run the **Flask + OpenCV + YOLO26n backend on a local LAN host** (laptop, lab PC, or Raspberry Pi on the same Wi-Fi as the ESP32-CAM), and publish the local Flask backend over HTTPS using a **secure tunnel**:

```mermaid
flowchart LR
    CAM["ESP32-CAM on Rover<br/>LAN MJPEG Stream<br/>http://&lt;ESP32_IP&gt;/stream"] -->|Local Wi-Fi| FLASK["Flask + OpenCV + YOLO26n<br/>Local LAN Host (:5000)"]
    FLASK -->|Outbound HTTPS Tunnel<br/>e.g. cloudflared / ngrok| TUNNEL["Public HTTPS Endpoint<br/>https://api.your-domain.com"]
    USER["Operator Browser"] -->|Loads UI| FE["Deployed React + Vite App<br/>https://rover.your-domain.com"]
    USER -->|HTTPS REST & WSS Socket.IO<br/>VITE_API_URL| TUNNEL
```

### 2.3 Exact Configuration Steps for Production Deployment
1. **Configure Flask Backend (`robotic-car-controller/backend/.env`):**
   - `CAMERA_URL=http://<ESP32_CAM_LAN_IP>:<PORT>/stream` (e.g., `http://10.214.228.107:81/stream` for `CameraWebServer`, or `http://<IP>/stream` on port `80` for `esp32_cam_all_in_one.ino`).
   - `FRONTEND_URL=<your-deployed-cloudflare-workers-url>` (exact origin allowed by `Flask-CORS` and `Flask-SocketIO` in `backend/config.py`).
   - `HOST=127.0.0.1`, `PORT=5000`.
2. **Expose Port `5000` Over HTTPS (Without Router Port-Forwarding):**
   - Using **Cloudflare Tunnel** (`cloudflared tunnel --url http://localhost:5000` or a named tunnel) gives you an `https://...` URL supporting both HTTP MJPEG streams and `wss://` Socket.IO WebSockets.
3. **Configure Frontend Build (`robotic-car-controller/frontend/.env`):**
   - Set `VITE_API_URL=https://your-backend-tunnel-url` before running `npm run build`.
   - `frontend/src/services/api.js` and `socket.js` automatically route REST calls, `/api/camera/stream`, `/api/camera/processed-stream`, and Socket.IO to `VITE_API_URL`.
4. **Bandwidth & Latency Tips for Deployed Streaming:**
   - Start with `FRAMESIZE_VGA` (`640x480`) or `QVGA` (`320x240`) and `jpeg_quality = 12` on ESP32-CAM, and `INFERENCE_SIZE=320` on Flask (`CPU`).
   - Use the **Camera ON/OFF** toggle in the dashboard (`POST /api/camera/stop` / `POST /api/camera/start`) when idle so the backend releases the MJPEG socket and pauses YOLO26 inference.
   - Ensure strong 2.4 GHz RSSI (`> -70 dBm`) between rover and access point to prevent `Read timed out` disconnects.

---

## 3. How the Robot Car & Robotic Arm Are Controlled

Control operates in two layers across this project: **Web Dashboard -> Flask Backend (currently simulation)** and **Firmware Hardware Control (on the dual-ESP32 robot)**.

### 3.1 Dashboard -> Flask Control Layer (Currently Active in Software Simulation)
- **Chassis Drive (Mecanum 9-Direction + Joystick):**
  - UI components (`MovementControl.jsx`, `VirtualJoystick.jsx`) emit Socket.IO events `cmd_car_move` (`{ direction, speed }`), `cmd_joystick` (`{ x, y }`), or REST `POST /api/simulation/control`.
  - Supported directions (`car_simulator.py`): `forward`, `backward`, `left`, `right`, `forward_left`, `forward_right`, `backward_left`, `backward_right`, `rotate_left`, `rotate_right`, `stop` (`speed`: `0–255`).
- **3-DOF Arm + Gripper:**
  - UI (`RoboticArmControl.jsx`) emits `cmd_arm_move` (`{ base, shoulder, elbow, gripper }` or `{ preset }`) or `POST /api/simulation/control`.
  - Supported presets (`arm_simulator.py`): `home`, `ground_pickup`, `inspection`, `high_reach`, `carry`; joint ranges: `base` (`0°–180°`), `shoulder` (`0°–180°`), `elbow` (`0°–180°`), `gripper` (`0°–90°`).
  - Computes real-time 3-DOF forward kinematics `(X, Y, Z)` and workspace reach in `arm_simulator.py`.
- **Emergency Stop (E-Stop):**
  - Top navbar E-Stop emits `cmd_emergency_stop` (`POST /api/simulation/stop` with `{ "action": "trigger" }`), locking simulated drive and rejecting movement commands (`409 SimulationLockedError`) until explicitly reset (`cmd_reset_emergency`).

### 3.2 Physical Robot Hardware Layer (`main_esp32_all_in_one.ino`)
When actuating the physical chassis and arm, `main_esp32_all_in_one.ino` maps commands directly to GPIO PWM pins:

#### Mecanum Drive (`2x TB6612FNG` @ `20 kHz` 8-bit PWM, shared `STBY` on `GPIO 23`)
| Wheel | Driver Channel | ESP32 Pins (`IN1`, `IN2`) |
| :--- | :--- | :--- |
| Front-Left (`M1`) | Front `A` | `GPIO 25`, `GPIO 26` |
| Front-Right (`M2`) | Front `B` | `GPIO 27`, `GPIO 14` |
| Rear-Left (`M3`) | Rear `A` | `GPIO 18`, `GPIO 19` |
| Rear-Right (`M4`) | Rear `B` | `GPIO 32`, `GPIO 33` |

- Supports holonomic inverse kinematics (`vx, vy, w` -> `fl = vy + vx + w`, `fr = vy - vx - w`, `rl = vy - vx + w`, `rr = vy + vx - w`).
- Requires a continuous drive heartbeat (`< 500 ms`); otherwise the watchdog calls `emergencyStopMotors()` (`STBY = LOW`).

#### 3-DOF Manipulator Arm + Gripper (`50 Hz` LEDC 14-bit PWM, `2.5°/20 ms` slew ramp)
| Joint | Servo | ESP32 Pin | Safe Limits |
| :--- | :--- | :--- | :--- |
| Base Yaw | `MG90S` | `GPIO 13` | `0° – 180°` |
| Shoulder Pitch | `MG996R` | `GPIO 4` | `15° – 165°` |
| Elbow Pitch | `MG90S` | `GPIO 21` | `0° – 180°` |
| Gripper Claw | `SG90 / MG90S` | `GPIO 22` | `0° (clamped) – 80° (open)` |

#### UART Serial Packet Protocol (`115200` baud, NMEA XOR Checksum `*XX`)
`esp32_cam_all_in_one.ino` exposes HTTP endpoints on Port `80` and forwards checksummed packets over UART to the Main ESP32:
- **Drive:** `GET /cmd?dir=F&spd=180` -> `<DIR:F,180*XX>\n` (`F, B, L, R, Q, E, Z, C, <, >, S`)
- **Arm Joints:** `GET /arm?base=90&shoulder=90&elbow=45&grip=0` -> `<ARM:90,90,45,0*XX>\n`
- **Arm Presets:** `GET /preset?id=0` -> `<PST:0*XX>\n` (`0`=Stow, `1`=Inspect, `2`=Floor Reach, `3`=Carry)
- **E-Stop:** `GET /stop` -> `<STP:0*XX>\n` (immediately pulls `STBY` `LOW`)
- **Telemetry Back-Channel (`Main -> CAM` @ `4 Hz`):** `<TLM:batt_mv,flags,base,shoulder,elbow,grip*XX>\n`, readable via `GET /status` (`batt_mv`, `flags`, joint angles, `link_ok`).

### 3.3 Bridging the Dashboard to Physical Hardware (When Ready for Hardware Bench Tests)
To drive physical actuators from the React + Flask dashboard instead of simulation-only mode:
1. Keep `SIMULATION_MODE=true` during UI/vision testing.
2. Add an explicit, gated hardware bridge adapter in the Flask backend (enabled only when `SIMULATION_MODE=false`) that forwards validated `cmd_car_move`, `cmd_arm_move`, and `cmd_emergency_stop` actions either:
   - **Over Wi-Fi HTTP** to the ESP32-CAM endpoints (`/cmd`, `/arm`, `/preset`, `/stop`) running `esp32_cam_all_in_one.ino`, **or**
   - **Over USB UART (`pyserial`)** directly to the Main ESP32 (`115200` baud) sending `<DIR:...>`, `<ARM:...>`, and `<STP:0*XX>` frames.
3. Send continuous drive heartbeats every `150–200 ms` while holding a D-Pad/joystick direction, and always send `DIR:S,0` + `STP:0` on button release, tab blur, or Socket.IO disconnect so the `500 ms` hardware watchdog stops the rover immediately on signal loss.
