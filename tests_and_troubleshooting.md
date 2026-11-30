# Testing, Calibration, and Troubleshooting Guide
**Project:** Bomb Disposal Robot (Educational Remote-Inspection Rover)  
**Safety Framing:** Student-built educational prototype for remote inspection and harmless object handling only.  
**Critical Disclaimer:** This device is NOT certified, shielded, intrinsically safe, or suitable for approaching, handling, detecting, or neutralizing real explosives, improvised explosive devices (IEDs), landmines, or hazardous ordnance.

---

## 1. Ten-Stage Systematic Staged Test Plan

Do NOT connect all subsystems together at once. Follow this rigorous 10-stage procedure to isolate faults, verify voltage levels, prevent component burnout, and ensure failsafe reliability.

```
 [Stage 1: Ratings Audit] ──► [Stage 2: DMM Buck Check] ──► [Stage 3: Main ESP32 Isolated]
                                                                        │
 [Stage 6: Mecanum Polarity] ◄── [Stage 5: UART Link Test] ◄── [Stage 4: ESP32-CAM Isolated]
            │
            ▼
 [Stage 7: Servo Calibration] ──► [Stage 8: Failsafe Cutoff] ──► [Stage 9: Integrated Drive]
                                                                        │
                                                                        ▼
                                                             [Stage 10: Safe Operation]
```

---

### Stage 1: Component Ratings & Physical Inspection
*Goal: Confirm all physical hardware matches safe operating limits before applying power.*
1. **TT Motor Rating Check:** Inspect yellow TT gearboxes. Measure coil resistance with DMM across terminals ($R_{\text{coil}} \approx 5.5 - 7.5\Omega$). Calculate stall current: $I_{\text{stall}} = V / R_{\text{coil}} \approx 6.0\text{V} / 6.0\Omega = 1.0\text{A}$. Confirm $< 1.2\text{A}$ continuous limit of TB6612.
2. **TB6612 Breakout Check:** Inspect solder pins. Verify `PWMA` and `PWMB` are securely bridged to `VCC` (3.3V) for 2-pin PWM mode.
3. **Mecanum Wheel Roller Check:** Verify that wheels are mounted in the **"O-configuration"** (Top view: rollers slant inward toward the center chassis).
4. **Capacitor Polarity:** Verify electrolytic capacitors have their negative (-) white stripe connected directly to GND.

---

### Stage 2: Open-Circuit Buck Converter Voltage Calibration
*Goal: Prevent overvoltage destruction of microcontrollers and drivers.*
1. Disconnect all microcontrollers, motor drivers, and servos from the power distribution board.
2. Insert 10A fuse into the fuse holder.
3. Plug in the 3S LiPo battery (11.1V - 12.6V) via XT60 connector.
4. Flip the Master Power Switch to **ON**.
5. Measure outputs with a calibrated Digital Multimeter (DMM):
   - **Motor Buck (XL4015):** Adjust multi-turn trimpot until DMM reads **$6.00\text{ V} \pm 0.05\text{ V}$**.
   - **Servo Buck (UBEC / Step-Down):** Verify jumper or adjust trimpot until DMM reads **$5.00\text{ V} \pm 0.05\text{ V}$**.
   - **Logic Buck (LM2596):** Adjust trimpot until DMM reads **$5.05\text{ V} \pm 0.05\text{ V}$**.
6. Switch OFF power. **NEVER connect microcontrollers while buck outputs exceed 5.25V!**

---

### Stage 3: Isolated Main ESP32 Bench Test
*Goal: Verify microcontroller bootloader, flashing, and failsafe startup states.*
1. Connect Main ESP32 DevKit V1 to PC via Micro-USB cable.
2. Open Arduino IDE (or PlatformIO). Select Board: `ESP32 Dev Module`.
3. Compile and flash `firmware/main_esp32/main_esp32.ino`.
4. Open Serial Monitor at **115200 baud**.
5. Verify boot output:
   ```text
   =============================================================
      BOMB DISPOSAL ROBOT - EDUCATIONAL REMOTE ROVER FIRMWARE   
      Scope: Harmless object inspection and manipulation only   
   =============================================================
   [INIT] Initializing TB6612FNG Motor Drivers... DONE. (Motors Safe & STBY LOW)
   [INIT] Initializing 3-DOF Arm + Gripper Servos... DONE. (Servos Attached & Set to Stow)
   [INIT] Initializing Watchdog Failsafe & Battery ADC... DONE.
   [INIT] Initializing Inter-Board UART2 (GPIO 16/17 @ 115200bps)... DONE.
   [SYSTEM] Main Actuator Controller Ready. Awaiting commands.
   ```
6. Probe GPIO 23 (`STBY`) with DMM: must measure **0.00 V (LOW)**.

---

### Stage 4: Isolated ESP32-CAM Bench Test
*Goal: Flash camera, verify video stream, and test local web server.*
1. Connect FTDI USB-to-UART programmer to ESP32-CAM:
   - FTDI `VCC (5V)` $\rightarrow$ ESP32-CAM `5V`
   - FTDI `GND` $\rightarrow$ ESP32-CAM `GND`
   - FTDI `TX` $\rightarrow$ ESP32-CAM `U0RXD (GPIO 3)`
   - FTDI `RX` $\rightarrow$ ESP32-CAM `U0TXD (GPIO 1)`
   - Jumper wire: ESP32-CAM `GPIO 0` $\rightarrow$ `GND`.
2. Connect FTDI to PC, select board `AI Thinker ESP32-CAM`, compile and upload `firmware/esp32_cam/esp32_cam.ino`.
3. Disconnect `GPIO 0` from GND. Press RST button on ESP32-CAM.
4. On a mobile phone or laptop, open Wi-Fi settings and connect to **`ROVER-INSPECTION-AP`** (Password: `rover1234`).
5. Open browser at **`http://192.168.4.1`**. Verify responsive dashboard loads and live MJPEG video stream renders smoothly.

---

### Stage 5: Inter-Board Control Path & Heartbeat Verification
*Goal: Confirm error-free UART packet forwarding from browser to actuator MCU.*
1. Disconnect FTDI programmer from ESP32-CAM.
2. Wire inter-board UART lines:
   - ESP32-CAM `U0TXD (GPIO 1)` $\rightarrow$ Main ESP32 `GPIO 16 (RX2)`
   - ESP32-CAM `U0RXD (GPIO 3)` $\rightarrow$ Main ESP32 `GPIO 17 (TX2)`
   - Common Ground: Connect ESP32-CAM `GND` to Main ESP32 `GND`.
3. Power both boards from the Logic Buck (5.05V) or separate USB cables.
4. Open web interface on phone. Press and hold Forward (`▲`).
5. On the Main ESP32 USB Serial Monitor, observe received commands and verify onboard blue LED blinks.

---

### Stage 6: Elevated Chassis Motor & Mecanum Polarity Calibration
*Goal: Calibrate wheel spin directions and roller kinematics without floor friction.*
1. Place the rover chassis on a stable stand so all **four wheels are completely elevated off the ground**.
2. Power the Motor Rail (6.0V Buck) and Main ESP32.
3. On the web interface, press **FORWARD (`▲`)**:
   - Inspect all four wheels. All four wheels MUST rotate forward.
   - If any wheel spins backwards, set its inversion flag in `firmware/main_esp32/config.h`:
     ```cpp
     #define INVERT_FL_MOTOR  true  // Invert Front-Left motor if spinning backwards
     ```
4. Press **STRAFE RIGHT (`▶▶`)**:
   - Front-Left and Rear-Right wheels must spin **FORWARD**.
   - Front-Right and Rear-Left wheels must spin **REVERSE**.
5. Press **ROTATE CLOCKWISE (`↻`)**:
   - Left wheels (FL, RL) must spin **FORWARD**.
   - Right wheels (FR, RR) must spin **REVERSE**.

---

### Stage 7: Robotic Arm Servo Calibration & Travel Limits
*Goal: Verify joint motion without mechanical binding or overcurrent stall.*
1. Connect servo power leads ($V_+$) to the 5.0V Servo Buck.
2. Keep fingers clear of acrylic/metal linkages.
3. In the web interface, open the **ARM & GRIPPER** tab.
4. Move Joint 1 (Base Pan) slowly from 0° to 180°. Verify smooth rotation and zero linkage drag.
5. Move Joint 2 (Shoulder) from 45° to 135°. Measure servo supply current with DMM in series ($< 0.8\text{A}$ moving).
6. Test Gripper: Click **CLOSE (0°)** and **OPEN (80°)**. Confirm servo does not buzz or stall in the fully clamped position. If buzzing occurs, increase minimum clamp angle to 5° or 10°.

---

### Stage 8: Watchdog Link-Loss & Failsafe Cutoff Verification
*Goal: Prove rover halts immediately if radio communication drops.*
1. With wheels elevated, press and hold Forward (`▲`). Motors spin.
2. While holding the button, abruptly turn OFF Wi-Fi on the phone (or pull the UART wire between ESP32-CAM and Main ESP32).
3. **PASS CRITERIA:** All four motors MUST come to an immediate dead stop within **500 milliseconds**.
4. Confirm Main ESP32 Serial Monitor reports:  
   `[FAILSAFE] UART command stream timed out! Emergency stop engaged.`
5. Restore connection; confirm rover remains safely stopped until a fresh button press.

---

### Stage 9: Integrated Low-Speed Ground Test
*Goal: Validate real-world floor traction, strafe tracking, and battery telemetry.*
1. Place rover on a smooth, clean, level floor clear of obstacles.
2. Ensure master power switch is accessible.
3. Set speed slider to 50% (Speed 130).
4. Test forward driving, reverse driving, lateral strafing, and 360° spinning.
5. Inspect battery telemetry on phone UI: verify voltage reads nominal $\approx 11.1 - 12.4\text{V}$.
6. Pick up a harmless target object (e.g., an empty paper cup or light plastic cylinder) using the arm and gripper.

---

### Stage 10: Operational Guidelines & Safety Limits
1. Never test on uneven ground, gravel, or thick carpeting that can mechanically stall TT motors.
2. Disconnect 3S LiPo battery immediately after testing; never leave LiPo plugged in unattended.
3. Recharge battery using a certified balance charger when voltage drops below 10.5V.
4. **ABSOLUTE LIMITATION:** This rover is strictly an educational tool. Never deploy near explosive ordinance, gas leaks, combustible chemicals, or unverified packages.

---

## 2. Comprehensive Troubleshooting Matrix

| Symptom / Fault | Probable Root Cause | Diagnostic Step | Permanent Remedial Solution |
| :--- | :--- | :--- | :--- |
| **ESP32 boots into crash loop (Brownout detector triggered).** | Instantaneous voltage dip on 5V logic rail during Wi-Fi burst or motor start. | Measure 5V pin with oscilloscope or fast DMM min/max capture during startup. | • Separate Motor Buck and Logic Buck.<br>• Add $470\mu\text{F}$ low-ESR capacitor + $100\text{nF}$ ceramic cap directly across ESP32-CAM 5V/GND. |
| **ESP32-CAM fails to flash (`A fatal error occurred: Failed to connect to ESP32: Timed out waiting for packet header`).** | • GPIO 0 not grounded.<br>• TX/RX crossed.<br>• Power insufficient from USB adapter. | Check FTDI wiring and voltage. | • Ensure `GPIO 0` is tied to `GND` before power-on.<br>• Swap FTDI TX/RX.<br>• Power ESP32-CAM with external 5V/1A supply sharing FTDI GND. |
| **Motors twitch or spin violently when ESP32 powers on.** | Motor inputs connected to bootloader strapping pins (GPIO 12, 15, 2, 0). | Review pin map and boot logs. | Use conflict-checked pin map (`pin_map.md`). Keep `PIN_MOTOR_STBY` (GPIO 23) pulled LOW during startup. |
| **Rover drives diagonally or rotates when "Forward" is commanded.** | • Mecanum wheels mounted in wrong orientation.<br>• Individual motor wiring polarity inverted. | Inspect roller slant from top view. | • Reinstall wheels in **"O-configuration"**.<br>• Toggle `INVERT_FL_MOTOR` flags in `config.h`. |
| **Rover moves very slowly or TB6612 gets scorching hot.** | Motor buck voltage set too high ($>8\text{V}$) or motor mechanically stalled. | Measure TB6612 temperature and Motor Rail voltage. | Adjust Motor Buck to strictly **$6.00\text{ V}$**. Lubricate gearboxes. Ensure wheel screws do not bind against chassis plate. |
| **Servos jitter, hum loudly, or jerk erratically.** | • Powering servos from ESP32 3.3V or logic rail.<br>• Mechanical binding against end stops. | Measure servo bus voltage during movement. | • Power servos strictly from dedicated **$5.0\text{V}$ Servo UBEC**.<br>• Add $1000\mu\text{F}$ capacitor across servo power rail.<br>• Adjust angle limits in `config.h`. |
| **Web UI controls work, but live video stream is black / frozen.** | • Insufficient memory (PSRAM not enabled or disabled in camera config).<br>• Camera ribbon cable unseated. | Check ESP32-CAM serial monitor for `Camera probe failed`. | Unlatch FPC connector, clean camera ribbon cable contacts, reseat firmly, and relatch connector. |
| **Main ESP32 ignores commands from ESP32-CAM.** | • Missing common ground.<br>• UART baud rate mismatch.<br>• Inverted TX/RX pins. | Measure continuity between ESP32 GND and ESP32-CAM GND. | Connect ESP32-CAM U0TX to Main ESP32 GPIO 16 (RX2), U0RX to Main ESP32 GPIO 17 (TX2), and share common GND. |
