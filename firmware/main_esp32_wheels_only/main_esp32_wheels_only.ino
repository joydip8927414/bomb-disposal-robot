/**
 * ==============================================================================================
 * PROJECT: BOMB DISPOSAL ROBOT — L298N WI-FI WHEELS CONTROLLER (MAIN ESP32)
 * FILE: main_esp32_wheels_only.ino
 * ==============================================================================================
 * HARDWARE TARGET: Classic ESP32 DevKit V1 (30-Pin) + 1x L298N Motor Driver
 * CORE COMPATIBILITY: Arduino-ESP32 Core 2.x, 3.x, and 4.0.0
 * LIBRARIES REQUIRED: None (Built-in WiFi.h and ESP-IDF esp_http_server.h)
 *
 * L298N WIRING (REMOVE ENA & ENB JUMPER CAPS FIRST!):
 * - Left Motors  (OUT1, OUT2 = FL + RL parallel): ENA=GPIO 32, IN1=GPIO 25, IN2=GPIO 26
 * - Right Motors (OUT3, OUT4 = FR + RR parallel): ENB=GPIO 33, IN3=GPIO 27, IN4=GPIO 14
 * - L298N 12V/VMS : 7.4V 2S Battery (+)   [Keep 5V-EN jumper ON, leave L298N 5V pin open]
 * - LM2596 5.0V   : ESP32 VIN (Dedicated power for ESP32 only)
 * - Common GND    : Battery (-), LM2596 OUT-, L298N GND, and ESP32 GND all tied together
 *
 * HOW TO DRIVE OVER WI-FI:
 * 1. Connect phone/PC to Wi-Fi SSID: ROVER-WIFI (Password: rover1234)
 * 2. Turn OFF Mobile Data on phone and open: http://192.168.4.1
 * ==============================================================================================
 */

// clang-format off
#include <Arduino.h>
#include <WiFi.h>
#include <esp_system.h>
#include "esp_http_server.h"
// clang-format on

// ==============================================================================================
// 1. WI-FI HOTSPOT CREDENTIALS
// ==============================================================================================
#define AP_SSID                  "ROVER-WIFI"
#define AP_PASSWORD              "rover1234"     // Minimum 8 characters

// ==============================================================================================
// 2. HARDWARE PIN DEFINITIONS (L298N — NO SERVOS)
// ==============================================================================================
// Channel A: Left Motors (Front-Left + Rear-Left in parallel on OUT1/OUT2)
#define PIN_ENA                  32      // L298N ENA (Left Speed PWM)
#define PIN_IN1                  25      // L298N IN1 (Left Forward)
#define PIN_IN2                  26      // L298N IN2 (Left Reverse)

// Channel B: Right Motors (Front-Right + Rear-Right in parallel on OUT3/OUT4)
#define PIN_IN3                  27      // L298N IN3 (Right Forward)
#define PIN_IN4                  14      // L298N IN4 (Right Reverse)
#define PIN_ENB                  33      // L298N ENB (Right Speed PWM)

// Battery Monitoring ADC & Onboard Status LED
#define PIN_BATT_ADC             34      // 100k/20k divider midpoint (ADC1)
#define PIN_STATUS_LED           2       // Onboard blue LED

// ==============================================================================================
// 3. TIMING, TUNING & MOTOR INVERSION SETTINGS
// ==============================================================================================
#define FAILSAFE_TIMEOUT_MS      1500    // Auto-stop if Wi-Fi button released or signal drops
#define RAMP_INTERVAL_MS         20      // Smooth acceleration tick (50 Hz)
#define RAMP_STEP_PWM            30      // PWM step per 20ms (~140ms smooth soft-start, instant stop)
#define TURN_SPEED_RATIO         0.85f   // Slightly gentler spin rate for accurate left/right steering

// Toggle to 'true' if either side spins backward when pressing Forward
#define INVERT_LEFT_MOTOR        false
#define INVERT_RIGHT_MOTOR       false

// Fine-tune straight Forward/Backward tracking if one side pulls (e.g., 0.95f)
#define LEFT_SPEED_TRIM          1.00f
#define RIGHT_SPEED_TRIM         1.00f

#define VDIV_MULTIPLIER          6.00f

// ==============================================================================================
// 4. GLOBAL STATE (SHARED BETWEEN HTTP SERVER TASK & MAIN LOOP)
// ==============================================================================================
httpd_handle_t httpServer = nullptr;

volatile bool motorsEnabled       = false;
volatile bool failsafeTriggered   = true;
volatile bool manualSerialMode    = false;
volatile bool wifiCmdPending      = false;
volatile char pendingDir          = 'S';
volatile uint8_t pendingSpeed     = 200;
volatile uint32_t lastHeartbeatMs = 0;
volatile uint8_t currentSpeed     = 200;
volatile char currentDirCode      = 'S';
int16_t targetLeftSpd             = 0;
int16_t targetRightSpd            = 0;
int16_t currentLeftSpd            = 0;
int16_t currentRightSpd           = 0;
uint32_t lastRampMs               = 0;
uint32_t lastBattMs               = 0;
float batteryVolts                = 7.4f;

// ==============================================================================================
// 5. EMBEDDED WI-FI CONTROLLER WEB INTERFACE (PROGMEM FLASH)
// ==============================================================================================
static const char INDEX_HTML[] PROGMEM = R"rawliteral(
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Rover Wi-Fi Control</title>
  <style>
    * { box-sizing: border-box; user-select: none; -webkit-user-select: none; -webkit-touch-callout: none; touch-action: none; }
    body {
      margin: 0; font-family: system-ui, -apple-system, sans-serif;
      background: #0b1120; color: #f1f5f9;
      display: flex; flex-direction: column; align-items: center; justify-content: center;
      min-height: 100vh; padding: 16px;
    }
    .card {
      width: 100%; max-width: 380px; background: #1e293b;
      border: 1px solid #334155; border-radius: 16px; padding: 20px;
      box-shadow: 0 12px 30px rgba(0,0,0,0.45);
    }
    h1 { margin: 0 0 6px; font-size: 18px; text-align: center; color: #38bdf8; letter-spacing: 0.5px; }
    .status-bar {
      display: flex; justify-content: space-between; font-size: 12px;
      background: #0f172a; padding: 8px 12px; border-radius: 8px; margin-bottom: 12px;
      border: 1px solid #334155;
    }
    .badge { font-weight: 700; color: #10b981; }
    .speed-box {
      background: #0f172a; padding: 12px; border-radius: 10px; margin-bottom: 12px;
      border: 1px solid #334155;
    }
    .speed-top { display: flex; justify-content: space-between; font-size: 13px; margin-bottom: 8px; }
    input[type=range] { width: 100%; accent-color: #38bdf8; cursor: pointer; }
    .spd-presets { display: flex; gap: 6px; margin-top: 8px; }
    .sp-btn {
      flex: 1; padding: 6px 0; border: 1px solid #334155; border-radius: 6px;
      background: #1e293b; color: #cbd5e1; font-size: 11px; font-weight: 700; cursor: pointer;
    }
    .sp-btn.on { background: #0284c7; border-color: #38bdf8; color: #fff; }
    .mode-row {
      display: flex; align-items: center; justify-content: center; gap: 8px;
      font-size: 12px; color: #cbd5e1; margin-bottom: 14px;
      background: #0f172a; padding: 9px; border-radius: 8px; border: 1px solid #334155;
      cursor: pointer;
    }
    .dpad {
      display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px;
      margin-bottom: 14px; touch-action: none;
    }
    .btn {
      height: 76px; border: 1px solid #475569; border-radius: 12px;
      background: #334155; color: #f8fafc; font-size: 15px; font-weight: 700;
      display: flex; flex-direction: column; align-items: center; justify-content: center;
      cursor: pointer; touch-action: none; transition: transform 0.06s, background 0.1s;
    }
    .btn span.arrow { font-size: 24px; line-height: 1.1; }
    .btn.active, .btn:active { background: #0284c7; border-color: #38bdf8; transform: scale(0.96); }
    .btn-stop { background: #dc2626; border-color: #ef4444; }
    .btn-stop:active { background: #b91c1c; }
    .empty { visibility: hidden; }
    .hint { text-align: center; font-size: 11px; color: #94a3b8; margin: 0; }
  </style>
</head>
<body oncontextmenu="return false;">
  <div class="card">
    <h1>ROVER WI-FI CONTROLLER</h1>
    <div class="status-bar">
      <span>STATE: <span class="badge" id="stTxt" style="color:#ef4444">STOPPED</span></span>
      <span>LINK: <span class="badge" id="lnkTxt" style="color:#38bdf8">WAIT</span></span>
    </div>

    <div class="speed-box">
      <div class="speed-top">
        <span>MOTOR SPEED</span>
        <span id="spdVal" style="color:#38bdf8;font-weight:700">200 (78%)</span>
      </div>
      <input type="range" id="spdSlider" min="110" max="255" value="200">
      <div class="spd-presets">
        <button class="sp-btn" onclick="setSpd(145)">LOW</button>
        <button class="sp-btn on" onclick="setSpd(200)">MED</button>
        <button class="sp-btn" onclick="setSpd(255)">HIGH</button>
      </div>
    </div>

    <label class="mode-row">
      <input type="checkbox" id="chkTap">
      <span>Tap-to-Move Mode (Tap arrow to drive, tap STOP to halt)</span>
    </label>

    <div class="dpad">
      <div class="empty"></div>
      <button class="btn" data-d="F"><span class="arrow">▲</span>FWD</button>
      <div class="empty"></div>

      <button class="btn" data-d="L"><span class="arrow">◀</span>LEFT</button>
      <button class="btn btn-stop" id="btnStop"><span class="arrow">■</span>STOP</button>
      <button class="btn" data-d="R"><span class="arrow">▶</span>RIGHT</button>

      <div class="empty"></div>
      <button class="btn" data-d="B"><span class="arrow">▼</span>BACK</button>
      <div class="empty"></div>
    </div>

    <p class="hint">Hold button to move (or enable Tap-to-Move above)<br>PC Keyboard: W / A / S / D or Arrow Keys</p>
  </div>

  <script>
    let speed = 200, activeDir = null, hbTimer = null, txCount = 0;
    const slider = document.getElementById('spdSlider');
    const spdVal = document.getElementById('spdVal');
    const stTxt  = document.getElementById('stTxt');
    const lnkTxt = document.getElementById('lnkTxt');
    const chkTap = document.getElementById('chkTap');

    const labels = { F:'FORWARD', B:'BACKWARD', L:'TURN LEFT', R:'TURN RIGHT', S:'STOPPED' };

    function updateSpdUI(val) {
      speed = parseInt(val);
      slider.value = speed;
      spdVal.textContent = speed + ' (' + Math.round((speed/255)*100) + '%)';
      document.querySelectorAll('.sp-btn').forEach(b => {
        b.classList.toggle('on', parseInt(b.getAttribute('onclick').match(/\d+/)[0]) === speed);
      });
    }

    function setSpd(val) {
      updateSpdUI(val);
      if (activeDir) sendCmd(activeDir);
    }

    slider.addEventListener('input', () => {
      updateSpdUI(slider.value);
      if (activeDir) sendCmd(activeDir);
    });

    function sendCmd(d) {
      stTxt.textContent = labels[d] || 'STOPPED';
      stTxt.style.color = (d === 'S') ? '#ef4444' : '#10b981';
      fetch('/cmd?dir=' + d + '&spd=' + speed + '&t=' + Date.now())
        .then(r => {
          if (r.ok) {
            txCount++;
            lnkTxt.textContent = 'OK (' + txCount + ')';
            lnkTxt.style.color = '#10b981';
          } else {
            lnkTxt.textContent = 'ERR';
            lnkTxt.style.color = '#ef4444';
          }
        })
        .catch(() => {
          lnkTxt.textContent = 'NO REPLY';
          lnkTxt.style.color = '#ef4444';
        });
    }

    function startMove(d) {
      document.querySelectorAll('.btn').forEach(b => b.classList.remove('active'));
      const b = document.querySelector(`.btn[data-d="${d}"]`);
      if (b) b.classList.add('active');
      activeDir = d;
      sendCmd(d);
      if (hbTimer) clearInterval(hbTimer);
      hbTimer = setInterval(() => { if (activeDir) sendCmd(activeDir); }, 250);
    }

    function stopMove() {
      if (hbTimer) { clearInterval(hbTimer); hbTimer = null; }
      activeDir = null;
      document.querySelectorAll('.btn').forEach(b => b.classList.remove('active'));
      sendCmd('S');
    }

    document.querySelectorAll('.btn[data-d]').forEach(btn => {
      const d = btn.getAttribute('data-d');

      btn.addEventListener('touchstart', (e) => {
        e.preventDefault();
        startMove(d);
      }, { passive: false });
      btn.addEventListener('touchend', (e) => {
        e.preventDefault();
        if (!chkTap.checked) stopMove();
      }, { passive: false });
      btn.addEventListener('touchcancel', (e) => {
        e.preventDefault();
        if (!chkTap.checked) stopMove();
      }, { passive: false });

      btn.addEventListener('mousedown', (e) => {
        if (e.button !== 0) return;
        startMove(d);
      });
      btn.addEventListener('mouseup', () => {
        if (!chkTap.checked) stopMove();
      });
    });

    document.getElementById('btnStop').addEventListener('touchstart', (e) => { e.preventDefault(); stopMove(); }, { passive: false });
    document.getElementById('btnStop').addEventListener('click', stopMove);
    chkTap.addEventListener('change', () => { if (!chkTap.checked) stopMove(); });
    window.addEventListener('blur', stopMove);
    window.addEventListener('contextmenu', e => e.preventDefault());

    const keyMap = {
      'ArrowUp':'F', 'w':'F', 'W':'F',
      'ArrowDown':'B', 's':'B', 'S':'B',
      'ArrowLeft':'L', 'a':'L', 'A':'L',
      'ArrowRight':'R', 'd':'R', 'D':'R'
    };
    window.addEventListener('keydown', (e) => {
      if (e.repeat) return;
      if (e.code === 'Space') { e.preventDefault(); stopMove(); return; }
      const d = keyMap[e.key];
      if (d) { e.preventDefault(); startMove(d); }
    });
    window.addEventListener('keyup', (e) => {
      if (keyMap[e.key] && !chkTap.checked) stopMove();
    });

    setInterval(() => {
      if (activeDir) return;
      fetch('/status?t=' + Date.now()).then(r => {
        if (r.ok) {
          lnkTxt.textContent = 'OK';
          lnkTxt.style.color = '#10b981';
        }
      }).catch(() => {
        lnkTxt.textContent = 'NO REPLY';
        lnkTxt.style.color = '#ef4444';
      });
    }, 1200);
  </script>
</body>
</html>
)rawliteral";

// ==============================================================================================
// 6. L298N MOTOR CONTROL (LEFT CHANNEL A & RIGHT CHANNEL B)
// ==============================================================================================
void setL298Side(uint8_t pinEn, uint8_t pinDir1, uint8_t pinDir2, int16_t speed, bool invert) {
    if (invert) speed = -speed;
    speed = constrain(speed, -255, 255);

    if (abs(speed) < 15) {
        digitalWrite(pinDir1, LOW);
        digitalWrite(pinDir2, LOW);
        analogWrite(pinEn, 0);
        return;
    }

    if (speed > 0) {
        digitalWrite(pinDir1, HIGH);
        digitalWrite(pinDir2, LOW);
        analogWrite(pinEn, speed);
    } else {
        digitalWrite(pinDir1, LOW);
        digitalWrite(pinDir2, HIGH);
        analogWrite(pinEn, -speed);
    }
}

void emergencyStopMotors() {
    digitalWrite(PIN_IN1, LOW);
    digitalWrite(PIN_IN2, LOW);
    digitalWrite(PIN_IN3, LOW);
    digitalWrite(PIN_IN4, LOW);
    analogWrite(PIN_ENA, 0);
    analogWrite(PIN_ENB, 0);

    targetLeftSpd = 0;
    targetRightSpd = 0;
    currentLeftSpd = 0;
    currentRightSpd = 0;
    motorsEnabled = false;
    currentDirCode = 'S';
}

void applyTankSpeeds(int16_t leftSpeed, int16_t rightSpeed) {
    if (leftSpeed == 0 && rightSpeed == 0) {
        digitalWrite(PIN_IN1, LOW);
        digitalWrite(PIN_IN2, LOW);
        digitalWrite(PIN_IN3, LOW);
        digitalWrite(PIN_IN4, LOW);
        analogWrite(PIN_ENA, 0);
        analogWrite(PIN_ENB, 0);
        motorsEnabled = false;
        return;
    }
    motorsEnabled = true;
    int16_t lOut = constrain((int16_t)(leftSpeed  * LEFT_SPEED_TRIM),  -255, 255);
    int16_t rOut = constrain((int16_t)(rightSpeed * RIGHT_SPEED_TRIM), -255, 255);
    setL298Side(PIN_ENA, PIN_IN1, PIN_IN2, lOut, INVERT_LEFT_MOTOR);
    setL298Side(PIN_ENB, PIN_IN3, PIN_IN4, rOut, INVERT_RIGHT_MOTOR);
}

int16_t rampStep(int16_t cur, int16_t tgt, int16_t step) {
    if (abs(tgt - cur) <= step) return tgt;
    return cur + (tgt > cur ? step : -step);
}

void updateMotorRamp() {
    if (currentDirCode == 'S') return;
    if (currentLeftSpd == targetLeftSpd && currentRightSpd == targetRightSpd) return;

    currentLeftSpd  = rampStep(currentLeftSpd,  targetLeftSpd,  RAMP_STEP_PWM);
    currentRightSpd = rampStep(currentRightSpd, targetRightSpd, RAMP_STEP_PWM);
    applyTankSpeeds(currentLeftSpd, currentRightSpd);
}

void driveDirection(char dirCode, uint8_t speed) {
    int16_t s = (int16_t)constrain(speed, 0, 255);
    int16_t turnSpd = max((int16_t)130, (int16_t)(s * TURN_SPEED_RATIO));
    currentDirCode = dirCode;

    switch (dirCode) {
        case 'F': // Forward: Both sides forward
            targetLeftSpd = s;
            targetRightSpd = s;
            break;
        case 'B': // Backward: Both sides reverse
            targetLeftSpd = -s;
            targetRightSpd = -s;
            break;
        case 'L': // Left Turn (swapped to match physical chassis orientation)
            targetLeftSpd = turnSpd;
            targetRightSpd = -turnSpd;
            break;
        case 'R': // Right Turn (swapped to match physical chassis orientation)
            targetLeftSpd = -turnSpd;
            targetRightSpd = turnSpd;
            break;
        case 'S':
        default:
            emergencyStopMotors();
            return;
    }

    // Immediate initial step for crisp button response, then smooth ramp
    currentLeftSpd  = rampStep(currentLeftSpd,  targetLeftSpd,  RAMP_STEP_PWM * 2);
    currentRightSpd = rampStep(currentRightSpd, targetRightSpd, RAMP_STEP_PWM * 2);
    applyTankSpeeds(currentLeftSpd, currentRightSpd);
}

// ==============================================================================================
// 7. ASYNC MULTI-SOCKET ESP-IDF HTTP SERVER HANDLERS
// ==============================================================================================
static esp_err_t indexHandler(httpd_req_t *req) {
    httpd_resp_set_type(req, "text/html");
    httpd_resp_set_hdr(req, "Cache-Control", "no-store, no-cache, must-revalidate");
    return httpd_resp_send(req, INDEX_HTML, HTTPD_RESP_USE_STRLEN);
}

static esp_err_t cmdHandler(httpd_req_t *req) {
    char q[64], dirBuf[8] = "S", spdBuf[8] = "200";
    if (httpd_req_get_url_query_str(req, q, sizeof(q)) == ESP_OK) {
        httpd_query_key_value(q, "dir", dirBuf, sizeof(dirBuf));
        httpd_query_key_value(q, "spd", spdBuf, sizeof(spdBuf));
    }

    char dir = (char)toupper(dirBuf[0]);
    int s = atoi(spdBuf);
    pendingSpeed = (s > 0) ? (uint8_t)constrain(s, 0, 255) : currentSpeed;
    pendingDir = dir;
    lastHeartbeatMs = millis();
    wifiCmdPending = true;

    httpd_resp_set_type(req, "text/plain");
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
    httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
    return httpd_resp_send(req, "OK", HTTPD_RESP_USE_STRLEN);
}

static esp_err_t statusHandler(httpd_req_t *req) {
    char json[64];
    snprintf(json, sizeof(json), "{\"batt\":%.2f,\"dir\":\"%c\"}", batteryVolts, currentDirCode);
    httpd_resp_set_type(req, "application/json");
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
    httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
    return httpd_resp_send(req, json, HTTPD_RESP_USE_STRLEN);
}

void startHttpServer() {
    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    config.server_port = 80;
    config.stack_size = 8192;
    config.max_open_sockets = 7;
    config.lru_purge_enable = true;
    config.max_uri_handlers = 6;

    if (httpd_start(&httpServer, &config) == ESP_OK) {
        httpd_uri_t uRoot   = { .uri = "/",       .method = HTTP_GET, .handler = indexHandler,  .user_ctx = nullptr };
        httpd_uri_t uCmd    = { .uri = "/cmd",    .method = HTTP_GET, .handler = cmdHandler,    .user_ctx = nullptr };
        httpd_uri_t uStatus = { .uri = "/status", .method = HTTP_GET, .handler = statusHandler, .user_ctx = nullptr };
        httpd_register_uri_handler(httpServer, &uRoot);
        httpd_register_uri_handler(httpServer, &uCmd);
        httpd_register_uri_handler(httpServer, &uStatus);
        Serial.println("[HTTP] Async Multi-Socket Web Controller Active on Port 80.");
    } else {
        Serial.println("[HTTP] ERROR: Failed to start HTTP server!");
    }
}

void sampleBatteryVoltage() {
    uint32_t sum = 0;
    for (int i = 0; i < 4; i++) sum += analogRead(PIN_BATT_ADC);
    float pinV = ((float)sum / 4.0f / 4095.0f) * 3.3f;
    batteryVolts = (0.15f * (pinV * VDIV_MULTIPLIER)) + (0.85f * batteryVolts);
}

void pollUsbSerial() {
    while (Serial.available() > 0) {
        char c = (char)toupper(Serial.read());
        if (c == '\n' || c == '\r' || c == ' ') continue;

        if (c == 'F' || c == 'B' || c == 'L' || c == 'R') {
            manualSerialMode = true;
            driveDirection(c, currentSpeed);
            Serial.printf("[USB MANUAL] Moving %c (Send 'S' to stop)\n", c);
        } else if (c == 'S') {
            manualSerialMode = false;
            emergencyStopMotors();
            Serial.println("[USB MANUAL] STOPPED");
        }
    }
}

// ==============================================================================================
// 8. SETUP & MAIN LOOP
// ==============================================================================================
void setup() {
    Serial.begin(115200);
    Serial.printf("Reset reason: %d\n", (int)esp_reset_reason());
    delay(100);
    Serial.println("\n==========================================================");
    Serial.println("  ROVER L298N WI-FI WHEELS CONTROLLER                     ");
    Serial.println("==========================================================");

    pinMode(PIN_STATUS_LED, OUTPUT);
    digitalWrite(PIN_STATUS_LED, LOW);
    pinMode(PIN_BATT_ADC, INPUT);
    analogSetPinAttenuation(PIN_BATT_ADC, ADC_11db);

    pinMode(PIN_ENA, OUTPUT);
    pinMode(PIN_IN1, OUTPUT);
    pinMode(PIN_IN2, OUTPUT);
    pinMode(PIN_IN3, OUTPUT);
    pinMode(PIN_IN4, OUTPUT);
    pinMode(PIN_ENB, OUTPUT);
    emergencyStopMotors();

    WiFi.mode(WIFI_AP);
    WiFi.setSleep(false);
    WiFi.softAP(AP_SSID, AP_PASSWORD);

    Serial.print("[WIFI] Hotspot Started -> SSID: ");
    Serial.print(AP_SSID);
    Serial.print(" | Password: ");
    Serial.println(AP_PASSWORD);
    Serial.print("[WIFI] Open browser & go to: http://");
    Serial.println(WiFi.softAPIP());

    startHttpServer();
}

void loop() {
    uint32_t now = millis();

    if (wifiCmdPending) {
        char dir = pendingDir;
        uint8_t spd = pendingSpeed;
        wifiCmdPending = false;

        currentSpeed = spd;
        manualSerialMode = false;
        failsafeTriggered = (dir == 'S');
        digitalWrite(PIN_STATUS_LED, (dir == 'S') ? LOW : HIGH);

        driveDirection(dir, currentSpeed);
        Serial.printf("CMD dir=%c spd=%u | L298N=%s\n", dir, currentSpeed, motorsEnabled ? "ACTIVE" : "STOPPED");
    }

    pollUsbSerial();

    if (now - lastRampMs >= RAMP_INTERVAL_MS) {
        lastRampMs = now;
        updateMotorRamp();
    }

    if (!manualSerialMode && !failsafeTriggered && (now - lastHeartbeatMs >= FAILSAFE_TIMEOUT_MS)) {
        failsafeTriggered = true;
        emergencyStopMotors();
        digitalWrite(PIN_STATUS_LED, LOW);
        Serial.println("[FAILSAFE] No command for 1500 ms, motors stopped");
    }

    if (now - lastBattMs >= 500) {
        lastBattMs = now;
        sampleBatteryVoltage();
    }

    delay(5);
}
