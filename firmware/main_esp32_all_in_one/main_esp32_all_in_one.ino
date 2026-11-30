/**
 * ==============================================================================================
 * PROJECT: BOMB DISPOSAL ROBOT (EDUCATIONAL REMOTE-INSPECTION ROVER)
 * FILE: main_esp32_all_in_one.ino — COMPLETE ALL-IN-ONE MAIN ACTUATOR FIRMWARE
 * ==============================================================================================
 * SAFETY DISCLAIMER:
 * Student-built prototype for remote inspection and harmless object handling only.
 * NOT certified or suitable for live explosives, IEDs, landmines, or hazardous ordnance.
 * 
 * HARDWARE TARGET: Classic ESP32 DevKit V1 (30-Pin ESP-WROOM-32)
 * CORE COMPATIBILITY: Arduino-ESP32 Core 2.x and Core 3.x (Auto-Detecting)
 * 
 * FEATURES:
 * 1. 4-Wheel Mecanum Omnidirectional Drive via 2x TB6612FNG Drivers (2-Pin PWM Mode + STBY)
 * 2. 3-DOF Manipulator Arm + 1-DOF Gripper (4 Micro-Servos with Slew-Rate Ramping)
 * 3. 500ms Hardware Watchdog (Auto-STOPS motors if command stream stops or link drops)
 * 4. Inter-Board UART2 Communication with AI-Thinker ESP32-CAM (GPIO 16 RX2, GPIO 17 TX2)
 * 5. Accepts BOTH Checksummed Frames (<DIR:F,180*XX>) AND Legacy Strings ("MoveCar,1\n")
 * 6. 3S LiPo Battery Voltage Telemetry via 100k/20k Resistor Divider on GPIO 34
 * ==============================================================================================
 */

#include <Arduino.h>
#include <esp_arduino_version.h>

// ==============================================================================================
// 1. HARDWARE PIN DEFINITIONS (SINGLE SOURCE OF TRUTH)
// ==============================================================================================

// Front TB6612FNG Motor Driver (Front-Left M1 & Front-Right M2)
// In 2-Pin Mode: PWMA and PWMB are hardwired to +3.3V on breakout board
#define PIN_FL_IN1               25      // Motor 1 (Front-Left) Forward PWM
#define PIN_FL_IN2               26      // Motor 1 (Front-Left) Reverse PWM
#define PIN_FR_IN1               27      // Motor 2 (Front-Right) Forward PWM
#define PIN_FR_IN2               14      // Motor 2 (Front-Right) Reverse PWM

// Rear TB6612FNG Motor Driver (Rear-Left M3 & Rear-Right M4)
#define PIN_RL_IN1               18      // Motor 3 (Rear-Left) Forward PWM
#define PIN_RL_IN2               19      // Motor 3 (Rear-Left) Reverse PWM
#define PIN_RR_IN1               32      // Motor 4 (Rear-Right) Forward PWM
#define PIN_RR_IN2               33      // Motor 4 (Rear-Right) Reverse PWM

// Shared Standby Pin (Controls BOTH Front and Rear TB6612 Drivers)
// Active HIGH. Held LOW during boot to keep H-bridges safely off until init completes.
#define PIN_MOTOR_STBY           23      

// Robotic Arm & Gripper Servos (Direct ESP32 LEDC 50Hz PWM)
#define PIN_SERVO_BASE           13      // Joint 1: Base Pan (Yaw)
#define PIN_SERVO_SHOULDER       4       // Joint 2: Shoulder (Pitch)
#define PIN_SERVO_ELBOW          21      // Joint 3: Elbow (Pitch)
#define PIN_SERVO_GRIPPER        22      // Joint 4: Gripper (Claw Clamp)

// Hardware UART2 Interconnect to ESP32-CAM
#define PIN_UART_RX              16      // Receives commands from ESP32-CAM U0TX
#define PIN_UART_TX              17      // Sends telemetry to ESP32-CAM U0RX
#define UART_BAUD_RATE           115200

// Battery Monitoring ADC (3S LiPo Voltage Divider: 100k / 20k)
#define PIN_BATT_ADC             34      // Input-only ADC1 pin
#define PIN_STATUS_LED           2       // Onboard blue LED

// ==============================================================================================
// 2. TIMING & SAFETY CONSTANTS
// ==============================================================================================
#define FAILSAFE_TIMEOUT_MS      500     // Auto-stop motors if no command received within 500ms
#define TELEMETRY_INTERVAL_MS    250     // Broadcast battery/state telemetry at 4 Hz
#define SERVO_UPDATE_INTERVAL_MS 20      // 50 Hz arm slew interpolation tick

// Motor PWM
#define MOTOR_PWM_FREQ           20000   // 20 kHz ultrasonic PWM (silent operation)
#define MOTOR_PWM_RES_BITS       8       // 8-bit resolution (0 - 255)

// Inversion flags (toggle to true if wire colors invert motor rotation)
#define INVERT_FL_MOTOR          false
#define INVERT_FR_MOTOR          false
#define INVERT_RL_MOTOR          false
#define INVERT_RR_MOTOR          false

// Servo PWM (50Hz, 14-bit resolution: 20000us period = 16384 ticks)
#define SERVO_PWM_FREQ           50
#define SERVO_PWM_RES_BITS       14
#define SERVO_MIN_US             544     // Pulse width at 0 deg
#define SERVO_MAX_US             2400    // Pulse width at 180 deg
#define ARM_SLEW_DEG_PER_TICK    2.5f    // Max degrees per 20ms tick (prevents violent jerks)

// Mechanical Safe Travel Limits (Degrees)
#define LIMIT_BASE_MIN           0
#define LIMIT_BASE_MAX           180
#define LIMIT_SHOULDER_MIN       15      // Avoids hitting chassis floor
#define LIMIT_SHOULDER_MAX       165
#define LIMIT_ELBOW_MIN          0
#define LIMIT_ELBOW_MAX          180
#define LIMIT_GRIPPER_MIN        0       // Fully clamped
#define LIMIT_GRIPPER_MAX        80      // Full open aperture

// Battery scaling constants (100k + 20k) / 20k = 6.00 multiplier
#define VDIV_MULTIPLIER          6.00f
#define BATT_WARNING_VOLTAGE     10.50f  // 3.5V per cell warning
#define BATT_CRITICAL_VOLTAGE    9.90f   // 3.3V per cell critical cut-off

// ==============================================================================================
// 3. CORE 2.x vs CORE 3.x LEDC COMPATIBILITY MACROS
// ==============================================================================================
#if defined(ESP_ARDUINO_VERSION) && ESP_ARDUINO_VERSION >= ESP_ARDUINO_VERSION_VAL(3, 0, 0)
  #define PWM_ATTACH(pin, ch, freq, res) ledcAttach(pin, freq, res)
  #define PWM_WRITE(pin, ch, val)        ledcWrite(pin, val)
#else
  #define PWM_ATTACH(pin, ch, freq, res) do { ledcSetup(ch, freq, res); ledcAttachPin(pin, ch); } while(0)
  #define PWM_WRITE(pin, ch, val)        ledcWrite(ch, val)
#endif

// LEDC Channel map (Core 2.x channel slots 0-11)
#define CH_FL1 0
#define CH_FL2 1
#define CH_FR1 2
#define CH_FR2 3
#define CH_RL1 4
#define CH_RL2 5
#define CH_RR1 6
#define CH_RR2 7
#define CH_SRV_BASE 8
#define CH_SRV_SH   9
#define CH_SRV_EL   10
#define CH_SRV_GRP  11

// ==============================================================================================
// 4. GLOBAL STATE STRUCTURES
// ==============================================================================================
HardwareSerial CamSerial(2);

struct ArmState {
    float baseTarget, shoulderTarget, elbowTarget, gripTarget;
    float baseCur,    shoulderCur,    elbowCur,    gripCur;
} armState = { 90, 90, 45, 0, 90, 90, 45, 0 };

bool motorsEnabled = false;
uint32_t lastHeartbeatMs = 0;
bool failsafeTriggered = true;
float batteryVolts = 11.8f;
uint8_t currentSpeed = 180;

uint32_t lastServoTickMs = 0;
uint32_t lastTelemetryTickMs = 0;

// ==============================================================================================
// 5. MOTOR DRIVER & MECANUM INVERSE KINEMATICS
// ==============================================================================================
void setChannelDuty(uint8_t pinIn1, uint8_t pinIn2, uint8_t ch1, uint8_t ch2, int16_t speed, bool invert) {
    if (invert) speed = -speed;
    speed = constrain(speed, -255, 255);

    if (abs(speed) < 15) {
        PWM_WRITE(pinIn1, ch1, 0);
        PWM_WRITE(pinIn2, ch2, 0);
        return;
    }

    // Sign/Magnitude 2-Pin PWM Mode (PWMA/PWMB tied to 3.3V)
    if (speed > 0) {
        PWM_WRITE(pinIn2, ch2, 0);
        PWM_WRITE(pinIn1, ch1, (uint32_t)speed);
    } else {
        PWM_WRITE(pinIn1, ch1, 0);
        PWM_WRITE(pinIn2, ch2, (uint32_t)(-speed));
    }
}

void emergencyStopMotors() {
    PWM_WRITE(PIN_FL_IN1, CH_FL1, 0);
    PWM_WRITE(PIN_FL_IN2, CH_FL2, 0);
    PWM_WRITE(PIN_FR_IN1, CH_FR1, 0);
    PWM_WRITE(PIN_FR_IN2, CH_FR2, 0);
    PWM_WRITE(PIN_RL_IN1, CH_RL1, 0);
    PWM_WRITE(PIN_RL_IN2, CH_RL2, 0);
    PWM_WRITE(PIN_RR_IN1, CH_RR1, 0);
    PWM_WRITE(PIN_RR_IN2, CH_RR2, 0);

    digitalWrite(PIN_MOTOR_STBY, LOW); // Disable H-bridge power stages
    motorsEnabled = false;
}

void enableMotorDrivers() {
    digitalWrite(PIN_MOTOR_STBY, HIGH);
    motorsEnabled = true;
}

void setRawWheelSpeeds(int16_t fl, int16_t fr, int16_t rl, int16_t rr) {
    if (fl == 0 && fr == 0 && rl == 0 && rr == 0) {
        emergencyStopMotors();
        return;
    }
    if (!motorsEnabled) {
        enableMotorDrivers();
    }
    setChannelDuty(PIN_FL_IN1, PIN_FL_IN2, CH_FL1, CH_FL2, fl, INVERT_FL_MOTOR);
    setChannelDuty(PIN_FR_IN1, PIN_FR_IN2, CH_FR1, CH_FR2, fr, INVERT_FR_MOTOR);
    setChannelDuty(PIN_RL_IN1, PIN_RL_IN2, CH_RL1, CH_RL2, rl, INVERT_RL_MOTOR);
    setChannelDuty(PIN_RR_IN1, PIN_RR_IN2, CH_RR1, CH_RR2, rr, INVERT_RR_MOTOR);
}

// Mecanum Inverse Kinematics for standard "O-configuration" (45 deg rollers)
void driveHolonomic(int16_t vx, int16_t vy, int16_t w) {
    if (vx == 0 && vy == 0 && w == 0) {
        emergencyStopMotors();
        return;
    }
    int32_t fl = (int32_t)vx + (int32_t)vy - (int32_t)w;
    int32_t fr = (int32_t)vx - (int32_t)vy + (int32_t)w;
    int32_t rl = (int32_t)vx - (int32_t)vy - (int32_t)w;
    int32_t rr = (int32_t)vx + (int32_t)vy + (int32_t)w;

    // Normalize speeds proportionally if any exceeds 255
    int32_t maxVal = max(abs(fl), max(abs(fr), max(abs(rl), abs(rr))));
    if (maxVal > 255) {
        fl = (fl * 255) / maxVal;
        fr = (fr * 255) / maxVal;
        rl = (rl * 255) / maxVal;
        rr = (rr * 255) / maxVal;
    }
    setRawWheelSpeeds((int16_t)fl, (int16_t)fr, (int16_t)rl, (int16_t)rr);
}

void driveNamedDirection(char dirCode, uint8_t speed) {
    int16_t s = (int16_t)speed;
    switch (dirCode) {
        case 'F': driveHolonomic(s,  0,  0); break; // Forward
        case 'B': driveHolonomic(-s, 0,  0); break; // Reverse
        case 'L': driveHolonomic(0, -s,  0); break; // Strafe Left
        case 'R': driveHolonomic(0,  s,  0); break; // Strafe Right
        case 'Q': driveHolonomic(s, -s,  0); break; // Diag Fwd-Left
        case 'E': driveHolonomic(s,  s,  0); break; // Diag Fwd-Right
        case 'Z': driveHolonomic(-s, -s, 0); break; // Diag Back-Left
        case 'C': driveHolonomic(-s, s,  0); break; // Diag Back-Right
        case 'J': driveHolonomic(0,  0, -s); break; // Rotate CCW
        case 'K': driveHolonomic(0,  0,  s); break; // Rotate CW
        case 'S':
        default:  emergencyStopMotors(); break;
    }
}

// ==============================================================================================
// 6. ROBOTIC ARM CONTROLLER (50Hz PWM & SLEW RAMPING)
// ==============================================================================================
uint32_t angleToLEDC(float angleDeg) {
    angleDeg = constrain(angleDeg, 0.0f, 180.0f);
    float pulseUs = SERVO_MIN_US + (angleDeg / 180.0f) * (SERVO_MAX_US - SERVO_MIN_US);
    return (uint32_t)((pulseUs * 16384.0f) / 20000.0f);
}

float slewStep(float current, float target, float step) {
    if (abs(target - current) <= step) return target;
    return current + (target > current ? step : -step);
}

void updateArmJoints() {
    // Slew interpolate to eliminate violent mechanical shocks and high current spikes
    armState.baseCur     = slewStep(armState.baseCur,     armState.baseTarget,     ARM_SLEW_DEG_PER_TICK);
    armState.shoulderCur = slewStep(armState.shoulderCur, armState.shoulderTarget, ARM_SLEW_DEG_PER_TICK);
    armState.elbowCur    = slewStep(armState.elbowCur,    armState.elbowTarget,    ARM_SLEW_DEG_PER_TICK);
    armState.gripCur     = slewStep(armState.gripCur,     armState.gripTarget,     ARM_SLEW_DEG_PER_TICK * 2.0f);

    PWM_WRITE(PIN_SERVO_BASE,     CH_SRV_BASE, angleToLEDC(armState.baseCur));
    PWM_WRITE(PIN_SERVO_SHOULDER, CH_SRV_SH,   angleToLEDC(armState.shoulderCur));
    PWM_WRITE(PIN_SERVO_ELBOW,    CH_SRV_EL,   angleToLEDC(armState.elbowCur));
    PWM_WRITE(PIN_SERVO_GRIPPER,  CH_SRV_GRP,  angleToLEDC(armState.gripCur));
}

void setArmTargets(float b, float sh, float el, float gr) {
    armState.baseTarget     = constrain(b,  (float)LIMIT_BASE_MIN,     (float)LIMIT_BASE_MAX);
    armState.shoulderTarget = constrain(sh, (float)LIMIT_SHOULDER_MIN, (float)LIMIT_SHOULDER_MAX);
    armState.elbowTarget    = constrain(el, (float)LIMIT_ELBOW_MIN,    (float)LIMIT_ELBOW_MAX);
    armState.gripTarget     = constrain(gr, (float)LIMIT_GRIPPER_MIN,  (float)LIMIT_GRIPPER_MAX);
}

void setArmPreset(int presetId) {
    switch (presetId) {
        case 0: setArmTargets(90.0f, 150.0f, 160.0f, 0.0f);  break; // Stow
        case 1: setArmTargets(90.0f, 90.0f,  90.0f,  40.0f); break; // Inspect
        case 2: setArmTargets(90.0f, 45.0f,  30.0f,  75.0f); break; // Floor Reach
        case 3: setArmTargets(90.0f, 110.0f, 70.0f,  0.0f);  break; // Carry
    }
}

// ==============================================================================================
// 7. BATTERY MONITOR & FAILSAFE WATCHDOG
// ==============================================================================================
void feedFailsafeWatchdog() {
    lastHeartbeatMs = millis();
    failsafeTriggered = false;
    digitalWrite(PIN_STATUS_LED, !digitalRead(PIN_STATUS_LED)); // Activity blink
}

void sampleBatteryVoltage() {
    uint32_t sum = 0;
    for (int i = 0; i < 4; i++) sum += analogRead(PIN_BATT_ADC);
    float rawAvg = (float)sum / 4.0f;
    float pinV = (rawAvg / 4095.0f) * 3.3f;
    float instantV = pinV * VDIV_MULTIPLIER;
    batteryVolts = (0.15f * instantV) + (0.85f * batteryVolts); // EMA filter
}

uint8_t getStatusFlags() {
    uint8_t f = 0;
    if (failsafeTriggered) f |= 0x01;
    if (batteryVolts < BATT_WARNING_VOLTAGE) f |= 0x02;
    if (batteryVolts < BATT_CRITICAL_VOLTAGE) f |= 0x04;
    return f;
}

// ==============================================================================================
// 8. SERIAL PROTOCOL (FRAMED XOR CHECKSUM + LEGACY STRING PARSER)
// ==============================================================================================
uint8_t computeXor(const char* data, size_t len) {
    uint8_t chk = 0;
    for (size_t i = 0; i < len; i++) chk ^= (uint8_t)data[i];
    return chk;
}

void sendTelemetryPacket() {
    uint16_t mv = (uint16_t)(batteryVolts * 1000.0f);
    char payload[90];
    snprintf(payload, sizeof(payload), "TLM:%u,%u,%.1f,%.1f,%.1f,%.1f",
             mv, getStatusFlags(), armState.baseCur, armState.shoulderCur, armState.elbowCur, armState.gripCur);
    uint8_t chk = computeXor(payload, strlen(payload));
    char packet[110];
    snprintf(packet, sizeof(packet), "<%s*%02X>\n", payload, chk);
    CamSerial.print(packet);
}

void parseFramedPacket(const char* frame) {
    const char* star = strrchr(frame, '*');
    if (!star) return;

    size_t payloadLen = star - frame;
    uint8_t expectedChk = computeXor(frame, payloadLen);
    uint8_t receivedChk = (uint8_t)strtol(star + 1, nullptr, 16);
    if (expectedChk != receivedChk) return; // Corrupt packet rejected

    char payload[80];
    if (payloadLen >= sizeof(payload)) return;
    strncpy(payload, frame, payloadLen);
    payload[payloadLen] = '\0';

    feedFailsafeWatchdog();

    if (strncmp(payload, "DIR:", 4) == 0) {
        char code = 'S'; int spd = 180;
        if (sscanf(payload + 4, "%c,%d", &code, &spd) >= 1) {
            currentSpeed = (uint8_t)constrain(spd, 0, 255);
            driveNamedDirection(code, currentSpeed);
        }
    } else if (strncmp(payload, "DRV:", 4) == 0) {
        int vx=0, vy=0, w=0;
        if (sscanf(payload + 4, "%d,%d,%d", &vx, &vy, &w) == 3) {
            driveHolonomic(vx, vy, w);
        }
    } else if (strncmp(payload, "ARM:", 4) == 0) {
        float b, sh, el, gr;
        if (sscanf(payload + 4, "%f,%f,%f,%f", &b, &sh, &el, &gr) == 4) {
            setArmTargets(b, sh, el, gr);
        }
    } else if (strncmp(payload, "PST:", 4) == 0) {
        int pid = 0;
        if (sscanf(payload + 4, "%d", &pid) == 1) {
            setArmPreset(pid);
        }
    } else if (strncmp(payload, "STP:", 4) == 0) {
        emergencyStopMotors();
    }
}

// Parses legacy string format: "MoveCar,1\n", "Speed,150\n", "Pan,90\n", "Tilt,90\n"
void parseLegacyLine(const char* line) {
    const char* comma = strchr(line, ',');
    if (!comma) return;

    char key[24];
    size_t kLen = comma - line;
    if (kLen >= sizeof(key)) return;
    strncpy(key, line, kLen);
    key[kLen] = '\0';

    int val = atoi(comma + 1);
    feedFailsafeWatchdog();

    if (strcmp(key, "MoveCar") == 0) {
        switch (val) {
            case 1:  driveNamedDirection('F', currentSpeed); break; // Forward
            case 2:  driveNamedDirection('B', currentSpeed); break; // Reverse
            case 3:  driveNamedDirection('L', currentSpeed); break; // Strafe Left
            case 4:  driveNamedDirection('R', currentSpeed); break; // Strafe Right
            case 5:  driveNamedDirection('Q', currentSpeed); break; // Diag Fwd-Left
            case 6:  driveNamedDirection('E', currentSpeed); break; // Diag Fwd-Right
            case 7:  driveNamedDirection('Z', currentSpeed); break; // Diag Back-Left
            case 8:  driveNamedDirection('C', currentSpeed); break; // Diag Back-Right
            case 9:  driveNamedDirection('J', currentSpeed); break; // Turn Left (CCW)
            case 10: driveNamedDirection('K', currentSpeed); break; // Turn Right (CW)
            case 0:
            default: emergencyStopMotors(); break;
        }
    } else if (strcmp(key, "Speed") == 0) {
        currentSpeed = (uint8_t)constrain(val, 0, 255);
    } else if (strcmp(key, "Pan") == 0) {
        armState.baseTarget = constrain((float)val, 0.0f, 180.0f);
    } else if (strcmp(key, "Tilt") == 0) {
        armState.shoulderTarget = constrain((float)val, 15.0f, 165.0f);
    }
}

void pollInboundSerial() {
    static char buf[100];
    static uint8_t idx = 0;
    static bool inFramed = false;

    while (CamSerial.available() > 0) {
        char c = (char)CamSerial.read();

        if (c == '<') {
            inFramed = true;
            idx = 0;
            continue;
        }
        if (c == '>') {
            if (inFramed && idx > 0) {
                buf[idx] = '\0';
                parseFramedPacket(buf);
            }
            inFramed = false;
            idx = 0;
            continue;
        }
        if (c == '\n' || c == '\r') {
            if (!inFramed && idx > 0) {
                buf[idx] = '\0';
                idx = 0;
                parseLegacyLine(buf);
            }
            continue;
        }
        if (idx < sizeof(buf) - 1) {
            buf[idx++] = c;
        } else {
            idx = 0;
            inFramed = false;
        }
    }
}

// ==============================================================================================
// 9. ARDUINO SETUP & MAIN LOOP
// ==============================================================================================
void setup() {
    // 1. USB Serial Monitor (UART0)
    Serial.begin(115200);
    delay(100);
    Serial.println("\n[SYSTEM] ESP32 All-In-One Rover Actuator Firmware Started.");

    // 2. Hardware UART2 Link to ESP32-CAM
    CamSerial.begin(UART_BAUD_RATE, SERIAL_8N1, PIN_UART_RX, PIN_UART_TX);

    // 3. Configure Status LED & Battery ADC
    pinMode(PIN_STATUS_LED, OUTPUT);
    digitalWrite(PIN_STATUS_LED, LOW);
    pinMode(PIN_BATT_ADC, INPUT);
    analogSetPinAttenuation(PIN_BATT_ADC, ADC_11db);

    // 4. Configure Motor Drivers (Attach 20kHz LEDC Channels & Force STBY LOW)
    pinMode(PIN_MOTOR_STBY, OUTPUT);
    digitalWrite(PIN_MOTOR_STBY, LOW);

    PWM_ATTACH(PIN_FL_IN1, CH_FL1, MOTOR_PWM_FREQ, MOTOR_PWM_RES_BITS);
    PWM_ATTACH(PIN_FL_IN2, CH_FL2, MOTOR_PWM_FREQ, MOTOR_PWM_RES_BITS);
    PWM_ATTACH(PIN_FR_IN1, CH_FR1, MOTOR_PWM_FREQ, MOTOR_PWM_RES_BITS);
    PWM_ATTACH(PIN_FR_IN2, CH_FR2, MOTOR_PWM_FREQ, MOTOR_PWM_RES_BITS);
    PWM_ATTACH(PIN_RL_IN1, CH_RL1, MOTOR_PWM_FREQ, MOTOR_PWM_RES_BITS);
    PWM_ATTACH(PIN_RL_IN2, CH_RL2, MOTOR_PWM_FREQ, MOTOR_PWM_RES_BITS);
    PWM_ATTACH(PIN_RR_IN1, CH_RR1, MOTOR_PWM_FREQ, MOTOR_PWM_RES_BITS);
    PWM_ATTACH(PIN_RR_IN2, CH_RR2, MOTOR_PWM_FREQ, MOTOR_PWM_RES_BITS);
    emergencyStopMotors();

    // 5. Configure Arm Servos (Attach 50Hz LEDC Channels to Safe Stow Pose)
    PWM_ATTACH(PIN_SERVO_BASE,     CH_SRV_BASE, SERVO_PWM_FREQ, SERVO_PWM_RES_BITS);
    PWM_ATTACH(PIN_SERVO_SHOULDER, CH_SRV_SH,   SERVO_PWM_FREQ, SERVO_PWM_RES_BITS);
    PWM_ATTACH(PIN_SERVO_ELBOW,    CH_SRV_EL,   SERVO_PWM_FREQ, SERVO_PWM_RES_BITS);
    PWM_ATTACH(PIN_SERVO_GRIPPER,  CH_SRV_GRP,  SERVO_PWM_FREQ, SERVO_PWM_RES_BITS);

    PWM_WRITE(PIN_SERVO_BASE,     CH_SRV_BASE, angleToLEDC(armState.baseCur));
    PWM_WRITE(PIN_SERVO_SHOULDER, CH_SRV_SH,   angleToLEDC(armState.shoulderCur));
    PWM_WRITE(PIN_SERVO_ELBOW,    CH_SRV_EL,   angleToLEDC(armState.elbowCur));
    PWM_WRITE(PIN_SERVO_GRIPPER,  CH_SRV_GRP,  angleToLEDC(armState.gripCur));

    lastHeartbeatMs = millis();
    failsafeTriggered = true;
    Serial.println("[SYSTEM] Initialization Complete. Awaiting Commands.");
}

void loop() {
    uint32_t now = millis();

    // Task 1: Poll Inbound Serial Commands
    pollInboundSerial();

    // Task 2: Failsafe Watchdog (Halt motors if no command within 500ms)
    if (!failsafeTriggered && (now - lastHeartbeatMs >= FAILSAFE_TIMEOUT_MS)) {
        failsafeTriggered = true;
        emergencyStopMotors();
        digitalWrite(PIN_STATUS_LED, HIGH); // Solid ON during failsafe stop
    }

    // Task 3: 50 Hz Servo Trajectory Slew Update
    if (now - lastServoTickMs >= SERVO_UPDATE_INTERVAL_MS) {
        lastServoTickMs = now;
        updateArmJoints();
    }

    // Task 4: 4 Hz Telemetry Transmission to ESP32-CAM
    if (now - lastTelemetryTickMs >= TELEMETRY_INTERVAL_MS) {
        lastTelemetryTickMs = now;
        sampleBatteryVoltage();
        sendTelemetryPacket();
    }
}
