# Bomb Disposal Robot (Educational Remote-Inspection Rover)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![ESP32 Core: 2.x / 3.x](https://img.shields.io/badge/ESP32%20Core-2.0.14%20%7C%203.0.x-green.svg)](https://github.com/espressif/arduino-esp32)
[![Platform: FreeRTOS / Arduino](https://img.shields.io/badge/Platform-Arduino%20%2F%20ESP--IDF-orange.svg)]()

> ### ⚠️ CRITICAL SAFETY LIMITATION & ETHICAL FRAMING NOTICE
> While this repository is titled **"Bomb Disposal Robot"** in accordance with academic project naming conventions, **this prototype is strictly a student-built educational rover designed exclusively for remote visual inspection and harmless object handling (e.g., retrieving plastic cups, pens, or light wooden blocks)**.
> 
> **UNDER NO CIRCUMSTANCES is this hobbyist device certified, shielded, intrinsically safe, hardened, or suitable for handling, approaching, detecting, or neutralizing real explosives, improvised explosive devices (IEDs), unexploded ordnance (UXO), landmines, or hazardous toxic materials.** Real explosive ordnance disposal operations must be conducted exclusively by trained, licensed, and certified bomb disposal professionals using military-grade, blast-rated equipment.

---

## 1. Project Overview & Architecture Decision

The rover is an omnidirectional mobile platform equipped with:
- **Mobility:** 4-Wheel Holonomic Mecanum Drive (4x yellow TT geared DC motors with 1:48 gearboxes).
- **Motor Control:** Dual Toshiba TB6612FNG dual H-bridges (Front and Rear pairs) in high-linearity 2-pin PWM drive/brake mode.
- **Manipulation:** 3-Link Articulated Manipulator (Base Yaw, Shoulder Pitch, Elbow Pitch) + 1-DOF Parallel Gripper (4 micro-servos).
- **Perception:** AI-Thinker ESP32-CAM with OV2640 sensor streaming live 640x480 MJPEG video at 15-25 FPS.
- **Operator Interface:** Mobile-first, zero-install, responsive HTML5/CSS3/JS web console served directly from the rover's local Wi-Fi Access Point.
- **Power System:** 3S Lithium-Polymer (11.1V nom / 12.6V max) battery decoupled into four isolated regulation branches.

---

### Architecture Decision: Strategy (A) — ESP32-CAM Web Host & Dedicated UART Interconnect

We evaluated two potential architectures for inter-processor coordination:
- **Architecture (A) [CHOSEN]:** The ESP32-CAM acts as the Wi-Fi Access Point, hosts the web interface, serves the live video stream, and forwards validated commands over a physical hardware UART link to the Main ESP32 DevKit V1.
- **Architecture (B) [REJECTED]:** Both boards connect via Wi-Fi, and the Main ESP32 hosts the web page while embedding the video stream from the camera's separate IP address.

#### Engineering Justification for Selecting Architecture (A):
1. **Single Point of Network Contact:** The operator connects their smartphone or laptop to a single Wi-Fi network (`ROVER-INSPECTION-AP`) and opens a single IP (`http://192.168.4.1`). There are no Cross-Origin Resource Sharing (CORS) blocks, mixed-content browser security errors, or dynamic DHCP IP discovery headaches.
2. **Deterministic Hardwired Latency:** Video streaming consumes the majority of Wi-Fi RF bandwidth. Relaying actuator control commands over a dedicated, physical **115200-baud Hardware Serial UART** completely eliminates Wi-Fi packet contention and contention-induced motor lag.
3. **Decoupled Actuator Safety:** The Main ESP32 does not run a Wi-Fi stack. This shields its CPU and LEDC PWM timers from RF background interrupts and brownouts, enabling a hardware watchdog that reliably cuts motor power within **500 ms** if communication is lost.

#### Complete End-to-End Data Path:
```
[ Operator Phone / Laptop ] 
             │  (Wi-Fi 802.11b/g • HTTP GET / WebSocket)
             ▼
[ AI-Thinker ESP32-CAM (OV2640 + Web Server) ]
             │  (Hardware UART Link • Framed ASCII Packets with XOR Checksum)
             │  • CAM U0TX (GPIO 1) ──► Main ESP32 RX2 (GPIO 16)
             │  • CAM U0RX (GPIO 3) ◄── Main ESP32 TX2 (GPIO 17)
             │  • Common Star Ground Reference
             ▼
[ Main ESP32 DevKit V1 (Actuator Controller) ]
             ├─► Front TB6612FNG (GPIO 25, 26, 27, 14, 23) ──► 2x Front Motors
             ├─► Rear TB6612FNG  (GPIO 18, 19, 32, 33, 23) ──► 2x Rear Motors
             ├─► 3-DOF Arm + Gripper Servos (GPIO 13, 4, 21, 22)
             └─► 3S LiPo Voltage Telemetry ADC (GPIO 34 via 100k/20k Divider)
```

---

## 2. Master Hardware Specifications & Board Variants

| Subsystem | Exact Component Model | Operating Voltage / Bus | Critical Verification Check |
| :--- | :--- | :--- | :--- |
| **Main Actuator MCU** | Classic ESP32 DevKit V1 (30-Pin NodeMCU-32S / ESP-WROOM-32) | 5.0V via VIN Pin (Internal 3.3V LDO) | Check pinout against [pin_map.md](file:///c:/Users/Asus/OneDrive/Desktop/4th%20yr%20prjct/pin_map.md) before wiring. |
| **Vision & Web MCU** | AI-Thinker ESP32-CAM with OV2640 Sensor & 4MB PSRAM | 5.0V via 5V Pin (Internal 3.3V LDO) | Needs stable $\ge 1.0\text{A}$ transient supply during RF bursts. |
| **Dual Motor Drivers** | 2x Toshiba TB6612FNG Dual H-Bridge Breakout Boards | VM: 6.0V Regulated, VCC: 3.3V Logic | Confirm `PWMA` and `PWMB` are hardwired to 3.3V for 2-pin mode. |
| **Drive Motors** | 4x Yellow TT Geared DC Motors (1:48 gear reduction) | 6.0V DC Regulated (Stall: 0.8A-1.1A) | **DO NOT feed raw 11.1V-12.6V 3S LiPo into TT motors!** |
| **Traction Wheels** | 4x Mecanum Wheels (60mm or 80mm, 45° rollers) | Mechanical | **Mount in "O-configuration"** (rollers slant inward toward center). |
| **Arm Servos** | 1x MG996R (Shoulder) + 2x MG90S (Base/Elbow) + 1x SG90 (Claw) | 5.0V Dedicated Servo Rail | **NEVER power servos from ESP32 3.3V or 5V pins!** |
| **Battery Source** | 3S 11.1V 2200mAh 25C LiPo Battery Pack | 11.1V Nom / 12.6V Max (XT60) | Install 10A in-line fuse and heavy-duty 10A master switch. |
| **Power Regulators** | 1x XL4015 (6V Motor) + 1x UBEC (5V Servo) + 1x LM2596 (5V Logic) | Step-Down Buck Converters | Tune and verify output voltages with DMM before connecting loads. |

---

## 3. Repository Directory Structure

```
c:/Users/Asus/OneDrive/Desktop/4th yr prjct/
├── README.md                      # Primary project overview, architecture decision, setup guide
├── hardware.md                    # Power domains, buck analysis, thermal ratings, wiring rules
├── pin_map.md                     # Single source-of-truth pinout table and GPIO conflict audit
├── BOM.csv                        # Bill of materials with part numbers, quantities, ratings, costs
├── tests_and_troubleshooting.md   # 10-stage test plan, Mecanum calibration, diagnostic matrix
├── diagrams/
│   ├── system_block_diagram.mmd   # Mermaid source for system architecture
│   ├── system_block_diagram.jpg   # High-resolution JPEG block diagram
│   ├── circuit_diagram.jpg        # High-resolution JPEG circuit schematic with connection table
│   ├── tinkercad_wiring_diagram.jpg # Tinkercad-style component layout and wiring diagram
│   └── tinkercad_visual_render.jpg  # Photorealistic 3D visual render of rover electronics
├── firmware/
│   ├── main_esp32_all_in_one/         # Single complete code for Main ESP32
│   │   └── main_esp32_all_in_one.ino     # Self-contained motors, arm, failsafe & telemetry
│   └── esp32_cam_all_in_one/          # Single complete code for ESP32-CAM
│       └── esp32_cam_all_in_one.ino      # Self-contained camera, Wi-Fi AP, web server & UART bridge
├── web/                           # Standalone web console source files (for testing or preview)
│   ├── index.html                 # Mobile-first touch console layout
│   ├── style.css                  # Dark glassmorphic robotics styling
│   ├── app.js                     # Low-latency hold-to-move pointer handlers & telemetry loop
│   └── test_simulator.html        # Interactive software simulator with kinematics and serial log
└── start_test_interface.bat       # One-click Windows batch launcher for test simulator
```

---

## 4. Software Dependencies & Toolchain Setup

### 4.1 Arduino IDE Configuration
1. Install **Arduino IDE 2.x** (or PlatformIO in VS Code).
2. Add ESP32 Board Manager URL:
   ```text
   https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
   ```
3. Install **esp32 by Espressif Systems**:
   - Supported versions: **Core 2.0.14** or **Core 3.0.x / 3.1.x**.
   - *Note on Core 3.x:* The firmware incorporates preprocessor macros that automatically adapt LEDC timer APIs (`ledcAttach` vs `ledcSetup`) based on installed core version.
4. **No third-party libraries required!** The project relies entirely on core ESP32 peripherals (`WiFi.h`, `esp_camera.h`, `esp_http_server.h`, and hardware LEDC timers).

---

## 5. Step-by-Step Flashing Instructions

### 5.1 Flashing the Main ESP32 DevKit V1
1. Connect the Main ESP32 to your PC using a high-quality Micro-USB data cable.
2. In Arduino IDE:
   - **Board:** `ESP32 Dev Module`
   - **Upload Speed:** `921600` (or `115200` if cable is long)
   - **CPU Frequency:** `240MHz`
   - **Flash Frequency:** `80MHz`
   - **Flash Mode:** `QIO`
   - **Port:** Select the detected COM port (e.g., `COM3`, `COM5`).
3. Open `firmware/main_esp32/main_esp32.ino`.
4. Click **Upload**. If upload hangs at `Connecting... ___...___`, hold the physical **BOOT** button on the DevKit board until writing starts.
5. Open Serial Monitor at **115200 baud** to confirm initialization output.

---

### 5.2 Flashing the AI-Thinker ESP32-CAM
Because the ESP32-CAM lacks an onboard USB-to-UART chip, it must be flashed via an external **FTDI USB-to-Serial adapter**:

```
[ FTDI 3.3V/5V Adapter ]            [ AI-Thinker ESP32-CAM ]
     VCC (Set to 5V)   ─────────────► 5V Pin
     GND               ─────────────► GND Pin
     TX                ─────────────► U0RXD (GPIO 3)
     RX                ─────────────► U0TXD (GPIO 1)
                                      GPIO 0 ──┐
                                      GND    ──┘ (JUMPER TOGETHER TO FLASH)
```

1. **Jumper GPIO 0 to GND** on the ESP32-CAM.
2. If the ESP32-CAM is currently wired to the Main ESP32, **temporarily disconnect the inter-board TX/RX jumpers** to prevent serial bus contention during flashing!
3. In Arduino IDE:
   - **Board:** `AI Thinker ESP32-CAM`
   - **CPU Frequency:** `240MHz`
   - **Flash Frequency:** `80MHz`
   - **Flash Mode:** `QIO`
   - **Partition Scheme:** `Huge APP (3MB No OTA/1MB SPIFFS)`
   - **Upload Speed:** `115200` (or `460800`)
4. Open `firmware/esp32_cam/esp32_cam.ino`.
5. Press the physical **RST** button on the back of the ESP32-CAM, then immediately click **Upload** in Arduino IDE.
6. Once upload finishes (`Leaving... Hard resetting via RTS pin...`):
   - **Remove the GPIO 0 to GND jumper wire**.
   - Reconnect the UART link wires to the Main ESP32 (CAM U0TX $\rightarrow$ Main GPIO 16, CAM U0RX $\rightarrow$ Main GPIO 17).
   - Press the **RST** button once to boot into normal camera execution mode.

---

## 6. Wi-Fi Setup & Web Interface Operation

1. Power on the robot via the Master Battery Switch.
2. On your smartphone, tablet, or laptop, scan for available Wi-Fi networks.
3. Connect to:
   - **SSID:** `ROVER-INSPECTION-AP`
   - **Password:** `rover1234`
4. Open any modern web browser (Chrome, Safari, Firefox, Edge) and navigate to:
   ```text
   http://192.168.4.1
   ```
5. **Console Controls Overview:**
   - **Hold-to-Move D-Pad:** Press and hold any directional button (Forward, Reverse, Strafe Left, Strafe Right, Diagonals, Rotation). The rover moves only while the button is held. Releasing your finger or moving pointer out immediately triggers a STOP.
   - **Speed Slider:** Dynamically limits maximum motor PWM duty cycle (80 to 255).
   - **Robotic Arm Sliders:** Controls Base Pan (0°-180°), Shoulder (15°-165°), Elbow (0°-180°), and Gripper (0°-80°). Includes smooth trajectory slew-rate limiting to prevent servo current spikes.
   - **Macro Preset Buttons:** Single-click poses for **STOW**, **INSPECT**, **FLOOR REACH**, and **CARRY**.
   - **Telemetry Gauge:** Displays live battery voltage (with red alert below 10.5V) and link ping latency.
   - **Emergency Stop:** Prominent red button instantly kills all motor PWM outputs and disables the TB6612 `STBY` pin.

---

## 7. Power Safety Rules (Quick Summary)

- **Do NOT run TT motors or TB6612 VM directly off 3S LiPo (12.6V).** Motors will overheat and destroy the plastic gearboxes. Motor rail must be bucked to **6.0V**.
- **Do NOT power servos from the ESP32.** Servos peak up to 2A and will instantly reset the microcontrollers. Use a dedicated 5V 3A-5A buck.
- **Do NOT rely on a single LM2596 module.** A single LM2596 cannot supply motors, servos, and two ESP32s simultaneously. Follow the 4-domain isolated topology in [hardware.md](file:///c:/Users/Asus/OneDrive/Desktop/4th%20yr%20prjct/hardware.md).
- **Measure buck outputs with a digital multimeter BEFORE connecting microcontrollers.**

---

## 8. Hardware Facts Requiring User Confirmation Before Power-On

Before turning on the master power switch with the 3S LiPo battery, the user/builder **MUST PHYSICALLY CONFIRM**:
1. **Classic ESP32 DevKit V1 Pinout:** Confirm whether your specific board has 30 pins or 36 pins, and verify physical pin labeling against [pin_map.md](file:///c:/Users/Asus/OneDrive/Desktop/4th%20yr%20prjct/pin_map.md).
2. **TT Motor Stall Current:** Measure coil resistance on your motors to confirm stall current is within the 1.2A limit of the TB6612 driver.
3. **Mecanum Wheel Orientation:** Looking down at the chassis, verify the rollers form an **"O-shape"** pointing inward toward the center.
4. **Buck Converter Voltage:** Use a multimeter to verify Buck #1 is set to $6.0\text{V}$, Buck #2 is set to $5.0\text{V}$, and Buck #3 is set to $5.05\text{V}$.
5. **Servo End-Stop Travel:** Manually move arm joints to ensure brackets do not pinch wires or physically bind.

---

## 9. Verification & Test Plan

For the complete 10-stage testing checklist, diagnostic calibration steps, and troubleshooting matrix, refer to [tests_and_troubleshooting.md](file:///c:/Users/Asus/OneDrive/Desktop/4th%20yr%20prjct/tests_and_troubleshooting.md).
