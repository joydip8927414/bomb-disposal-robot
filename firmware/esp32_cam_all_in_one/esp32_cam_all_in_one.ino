/**
 * ==============================================================================================
 * PROJECT: BOMB DISPOSAL ROBOT (EDUCATIONAL REMOTE-INSPECTION ROVER)
 * FILE: esp32_cam_all_in_one.ino — COMPLETE ALL-IN-ONE VIDEO STREAMER & WEB SERVER
 * ==============================================================================================
 * SAFETY DISCLAIMER:
 * Student-built prototype for remote inspection and harmless object handling only.
 * NOT certified or suitable for live explosives, IEDs, landmines, or hazardous ordnance.
 * 
 * HARDWARE TARGET: AI-Thinker ESP32-CAM with OV2640 Camera Sensor & 4MB External PSRAM
 * 
 * FEATURES:
 * 1. OV2640 Camera Sensor Init with PSRAM Frame Buffer Allocation (VGA 640x480 @ 25 FPS)
 * 2. Standalone Local Wi-Fi Access Point ("ROVER-INSPECTION-AP" @ 192.168.4.1)
 * 3. Complete Embedded Mobile Touch Console (HTML5/CSS3/JS) in Flash Memory
 * 4. High-Performance Asynchronous MJPEG Video Streamer (/stream) on Port 80
 * 5. Hardware Serial Bridge to Main ESP32 Actuator Controller with NMEA XOR Checksums
 * 6. Live Telemetry Extraction (3S LiPo Battery Voltage, Link Health, Joint Angles)
 * ==============================================================================================
 */

#include <Arduino.h>
#include <WiFi.h>
#include "esp_camera.h"
#include "esp_http_server.h"

// ==============================================================================================
// 1. AI-THINKER ESP32-CAM OV2640 PIN DEFINITIONS
// ==============================================================================================
#define PWDN_GPIO_NUM     32
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM      0
#define SIOD_GPIO_NUM     26
#define SIOC_GPIO_NUM     27
#define Y9_GPIO_NUM       35
#define Y8_GPIO_NUM       34
#define Y7_GPIO_NUM       39
#define Y6_GPIO_NUM       36
#define Y5_GPIO_NUM       21
#define Y4_GPIO_NUM       19
#define Y3_GPIO_NUM       18
#define Y2_GPIO_NUM        5
#define VSYNC_GPIO_NUM    25
#define HREF_GPIO_NUM     23
#define PCLK_GPIO_NUM     22

#define FLASH_LED_PIN      4     // High-power flash LED (disabled to prevent thermal overload)

// ==============================================================================================
// 2. WI-FI NETWORK CONFIGURATION (AP HOTSPOT OR HOME ROUTER STATION)
// ==============================================================================================
// Set to true to create a standalone hotspot ("ROVER-INSPECTION-AP" @ 192.168.4.1)
// Set to false to connect both robot and phone to your existing Home/Lab Wi-Fi router
#define WIFI_MODE_AP      true

// Mode A: Hotspot (Robot broadcasts its own Wi-Fi, no internet router needed)
#define AP_SSID           "ROVER-INSPECTION-AP"
#define AP_PASSWORD       "rover1234"

// Mode B: Station Mode (Robot joins your home/college Wi-Fi router)
#define STA_SSID          "YOUR_WIFI_NAME"
#define STA_PASSWORD      "YOUR_WIFI_PASSWORD"

#define UART_BAUD_RATE    115200

// Multipart MJPEG Stream Boundary Definition
#define PART_BOUNDARY "123456789000000000000987654321"
static const char* _STREAM_CONTENT_TYPE = "multipart/x-mixed-replace;boundary=" PART_BOUNDARY;
static const char* _STREAM_BOUNDARY     = "\r\n--" PART_BOUNDARY "\r\n";
static const char* _STREAM_PART         = "Content-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n";

// ==============================================================================================
// 3. TELEMETRY CACHE STRUCTURE
// ==============================================================================================
struct RoverTelemetry {
    uint16_t battMv;
    uint8_t  statusFlags;
    float    baseDeg;
    float    shoulderDeg;
    float    elbowDeg;
    float    gripperDeg;
    uint32_t lastReceivedMs;
} telemetry = { 11800, 0, 90.0f, 90.0f, 45.0f, 0.0f, 0 };

httpd_handle_t httpServer = nullptr;

// ==============================================================================================
// 4. EMBEDDED MOBILE WEB INTERFACE (PROGMEM FLASH MEMORY)
// ==============================================================================================
static const char INDEX_HTML[] PROGMEM = R"rawliteral(
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Rover Remote Inspection & Object Manipulator</title>
  <style>
    :root {
      --bg: #090d16; --card: rgba(18, 25, 38, 0.85); --border: rgba(148, 163, 184, 0.18);
      --text: #f8fafc; --muted: #64748b; --cyan: #38bdf8; --green: #10b981; --red: #ef4444; --blue: #2563eb;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; user-select: none; -webkit-tap-highlight-color: transparent; }
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); min-height: 100vh; display: flex; flex-direction: column; }
    header { display: flex; justify-content: space-between; align-items: center; padding: 8px 14px; background: rgba(10, 15, 26, 0.9); border-bottom: 1px solid var(--border); }
    .brand { display: flex; align-items: center; gap: 8px; }
    .badge { background: #ef4444; color: #fff; font-size: 10px; font-weight: 800; padding: 3px 6px; border-radius: 4px; }
    .status-group { display: flex; align-items: center; gap: 8px; font-size: 11px; font-family: monospace; }
    .meter { width: 30px; height: 8px; background: #334155; border-radius: 4px; overflow: hidden; display: inline-block; }
    .fill { height: 100%; background: var(--green); width: 80%; transition: width 0.3s; }
    .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--green); display: inline-block; box-shadow: 0 0 6px var(--green); }
    .dot.lost { background: var(--red); box-shadow: 0 0 6px var(--red); }
    .banner { background: rgba(239, 68, 68, 0.12); border-bottom: 1px solid rgba(239, 68, 68, 0.25); padding: 4px 10px; font-size: 10px; color: #fca5a5; text-align: center; }
    .grid { flex: 1; display: grid; grid-template-columns: 1fr 380px; gap: 12px; padding: 12px; max-width: 1400px; margin: 0 auto; width: 100%; }
    @media (max-width: 900px) { .grid { grid-template-columns: 1fr; padding: 8px; } }
    .viewport { position: relative; width: 100%; aspect-ratio: 4/3; background: #000; border-radius: 12px; overflow: hidden; border: 1px solid var(--border); }
    .viewport img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .v-overlay { position: absolute; top: 8px; left: 10px; right: 10px; display: flex; justify-content: space-between; font-size: 10px; }
    .pill { background: rgba(0,0,0,0.7); padding: 2px 6px; border-radius: 4px; font-weight: bold; }
    .panel { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 12px; display: flex; flex-direction: column; gap: 10px; }
    .tabs { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
    .tab { background: #0f172a; border: 1px solid var(--border); color: #94a3b8; padding: 8px; font-size: 11px; font-weight: bold; border-radius: 6px; cursor: pointer; }
    .tab.active { background: var(--blue); color: #fff; }
    .pane { display: none; flex-direction: column; gap: 8px; }
    .pane.active { display: flex; }
    .sbox { background: rgba(15, 23, 42, 0.5); padding: 6px 10px; border-radius: 6px; border: 1px solid var(--border); }
    .sbox-top { display: flex; justify-content: space-between; font-size: 10.5px; font-weight: bold; margin-bottom: 2px; }
    input[type="range"] { width: 100%; height: 6px; accent-color: var(--cyan); }
    .dpad { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; max-width: 250px; margin: 4px auto; width: 100%; touch-action: none; }
    .dbtn { background: #1e293b; border: 1px solid var(--border); color: #fff; aspect-ratio: 1/1; border-radius: 8px; font-size: 16px; font-weight: bold; cursor: pointer; display: flex; align-items: center; justify-content: center; touch-action: none; }
    .dbtn:active, .dbtn.pressed { background: var(--blue); border-color: var(--cyan); }
    .dbtn.halt { background: rgba(239, 68, 68, 0.25); color: #fca5a5; font-size: 11px; }
    .rot-bar { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
    .rot-btn { aspect-ratio: auto; padding: 8px 0; font-size: 11px; color: #93c5fd; }
    .psts { display: grid; grid-template-columns: repeat(4, 1fr); gap: 4px; margin-top: 4px; }
    .bpst { background: rgba(168, 85, 247, 0.2); border: 1px solid rgba(168, 85, 247, 0.4); color: #d8b4fe; padding: 6px 0; font-size: 10px; font-weight: bold; border-radius: 4px; cursor: pointer; text-align: center; }
    .btn-estop { width: 100%; background: #dc2626; border: 2px solid #ef4444; color: #fff; font-size: 12px; font-weight: 800; padding: 11px; border-radius: 8px; cursor: pointer; margin-top: auto; }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <span class="badge">EOD-EDU</span>
      <h1 style="font-size: 13px;">ROVER CONSOLE</h1>
    </div>
    <div class="status-group">
      <span id="txtBatt">--.- V</span>
      <div class="meter"><div class="fill" id="fillBatt"></div></div>
      <span class="dot" id="dotLink"></span>
      <span id="txtLink">ONLINE</span>
    </div>
  </header>

  <div class="banner">SAFETY: Student prototype for harmless objects only. Not for real explosives or mines.</div>

  <main class="grid">
    <section>
      <div class="viewport">
        <img id="streamImg" src="/stream" alt="Live Camera Video">
        <div class="v-overlay">
          <span class="pill" style="color: #ef4444;">● LIVE FEED</span>
          <button style="background: #334155; border: none; color: #fff; font-size: 9px; padding: 2px 6px; border-radius: 3px; cursor: pointer;" onclick="reloadStream()">RELOAD</button>
        </div>
      </div>
      <div style="font-size: 10px; font-weight: bold; color: #94a3b8; margin: 8px 0 4px;">ARM PRESET MACROS:</div>
      <div class="psts">
        <button class="bpst" onclick="sendPreset(0)">STOW</button>
        <button class="bpst" onclick="sendPreset(1)">INSPECT</button>
        <button class="bpst" onclick="sendPreset(2)">REACH</button>
        <button class="bpst" onclick="sendPreset(3)">CARRY</button>
      </div>
    </section>

    <section class="panel">
      <div class="tabs">
        <button class="tab active" id="btnTab1" onclick="switchTab(1)">ROVER MOBILITY</button>
        <button class="tab" id="btnTab2" onclick="switchTab(2)">ARM &amp; GRIPPER</button>
      </div>

      <div class="pane active" id="pane1">
        <div class="sbox">
          <div class="sbox-top"><span>SPEED THROTTLE</span><span id="txtSpd" style="color: var(--cyan);">180 (70%)</span></div>
          <input type="range" id="slSpd" min="80" max="255" value="180" oninput="updateSpeed(this.value)">
        </div>

        <div class="dpad">
          <button class="dbtn" data-c="Q">↖</button>
          <button class="dbtn" data-c="F">▲</button>
          <button class="dbtn" data-c="E">↗</button>
          <button class="dbtn" data-c="L">◀◀</button>
          <button class="dbtn halt" data-c="S">STOP</button>
          <button class="dbtn" data-c="R">▶▶</button>
          <button class="dbtn" data-c="Z">↙</button>
          <button class="dbtn" data-c="B">▼</button>
          <button class="dbtn" data-c="C">↘</button>
        </div>

        <div class="rot-bar">
          <button class="dbtn rot-btn" data-c="J">↺ ROTATE CCW</button>
          <button class="dbtn rot-btn" data-c="K">ROTATE CW ↻</button>
        </div>
        <p style="text-align: center; font-size: 10px; color: var(--muted);">HOLD to drive • Release to STOP (500ms Watchdog)</p>
      </div>

      <div class="pane" id="pane2">
        <div class="sbox">
          <div class="sbox-top"><span>JOINT 1: BASE PAN</span><span id="vBase" style="color: var(--cyan);">90°</span></div>
          <input type="range" id="sBase" min="0" max="180" value="90" oninput="onArmSlide()">
        </div>
        <div class="sbox">
          <div class="sbox-top"><span>JOINT 2: SHOULDER</span><span id="vSh" style="color: var(--cyan);">90°</span></div>
          <input type="range" id="sSh" min="15" max="165" value="90" oninput="onArmSlide()">
        </div>
        <div class="sbox">
          <div class="sbox-top"><span>JOINT 3: ELBOW</span><span id="vEl" style="color: var(--cyan);">45°</span></div>
          <input type="range" id="sEl" min="0" max="180" value="45" oninput="onArmSlide()">
        </div>
        <div class="sbox">
          <div class="sbox-top"><span>JOINT 4: GRIPPER</span><span id="vGr" style="color: var(--cyan);">0° (CLAMPED)</span></div>
          <input type="range" id="sGr" min="0" max="80" value="0" oninput="onArmSlide()">
          <div style="display: flex; gap: 4px; margin-top: 4px;">
            <button style="flex:1; padding:3px; background:#1e293b; color:#fff; border:1px solid #334155; font-size:9.5px; border-radius:3px;" onclick="setGrip(0)">CLOSE</button>
            <button style="flex:1; padding:3px; background:#1e293b; color:#fff; border:1px solid #334155; font-size:9.5px; border-radius:3px;" onclick="setGrip(40)">HALF</button>
            <button style="flex:1; padding:3px; background:#1e293b; color:#fff; border:1px solid #334155; font-size:9.5px; border-radius:3px;" onclick="setGrip(80)">OPEN</button>
          </div>
        </div>
      </div>

      <button class="btn-estop" onclick="triggerEStop()">EMERGENCY STOP (HALT ALL)</button>
    </section>
  </main>

  <script>
    let speed = 180, activeCode = null, driveTimer = null, armTimer = null;

    function switchTab(idx) {
      document.getElementById('btnTab1').className = idx === 1 ? 'tab active' : 'tab';
      document.getElementById('btnTab2').className = idx === 2 ? 'tab active' : 'tab';
      document.getElementById('pane1').className = idx === 1 ? 'pane active' : 'pane';
      document.getElementById('pane2').className = idx === 2 ? 'pane active' : 'pane';
    }

    function updateSpeed(v) {
      speed = parseInt(v);
      document.getElementById('txtSpd').textContent = speed + " (" + Math.round((speed/255)*100) + "%)";
      if (activeCode) sendDrive(activeCode);
    }

    function sendDrive(code) { fetch('/cmd?dir=' + code + '&spd=' + speed).catch(()=>{}); }

    function startDrive(c) {
      if (activeCode === c) return;
      activeCode = c;
      sendDrive(c);
      if (driveTimer) clearInterval(driveTimer);
      driveTimer = setInterval(() => { if (activeCode) sendDrive(activeCode); }, 150);
    }

    function stopDrive() {
      if (driveTimer) { clearInterval(driveTimer); driveTimer = null; }
      activeCode = null;
      document.querySelectorAll('.dbtn').forEach(b => b.classList.remove('pressed'));
      sendDrive('S');
    }

    document.querySelectorAll('.dbtn').forEach(b => {
      const c = b.getAttribute('data-c');
      if (!c) return;
      b.addEventListener('pointerdown', (e) => { e.preventDefault(); b.classList.add('pressed'); startDrive(c); });
      b.addEventListener('pointerup', (e) => { e.preventDefault(); b.classList.remove('pressed'); stopDrive(); });
      b.addEventListener('pointercancel', stopDrive);
    });

    window.addEventListener('blur', stopDrive);
    document.addEventListener('visibilitychange', () => { if (document.hidden) stopDrive(); });

    function triggerEStop() { stopDrive(); fetch('/stop').catch(()=>{}); }

    function onArmSlide() {
      const b = document.getElementById('sBase').value;
      const sh = document.getElementById('sSh').value;
      const el = document.getElementById('sEl').value;
      const gr = document.getElementById('sGr').value;

      document.getElementById('vBase').textContent = b + '°';
      document.getElementById('vSh').textContent = sh + '°';
      document.getElementById('vEl').textContent = el + '°';
      document.getElementById('vGr').textContent = gr == 0 ? '0° (CLAMPED)' : gr + '°';

      if (armTimer) clearTimeout(armTimer);
      armTimer = setTimeout(() => {
        fetch('/arm?base=' + b + '&shoulder=' + sh + '&elbow=' + el + '&grip=' + gr).catch(()=>{});
      }, 50);
    }

    function setGrip(deg) { document.getElementById('sGr').value = deg; onArmSlide(); }

    function sendPreset(id) {
      fetch('/preset?id=' + id).catch(()=>{});
      if (id === 0) setSliders(90, 150, 160, 0);
      else if (id === 1) setSliders(90, 90, 90, 40);
      else if (id === 2) setSliders(90, 45, 30, 75);
      else if (id === 3) setSliders(90, 110, 70, 0);
    }

    function setSliders(b, sh, el, gr) {
      document.getElementById('sBase').value = b; document.getElementById('sSh').value = sh;
      document.getElementById('sEl').value = el;   document.getElementById('sGr').value = gr;
      onArmSlide();
    }

    function reloadStream() { document.getElementById('streamImg').src = '/stream?t=' + Date.now(); }

    setInterval(() => {
      fetch('/status').then(r => r.json()).then(d => {
        document.getElementById('dotLink').className = 'dot';
        document.getElementById('txtLink').textContent = 'ONLINE';
        if (d.batt_mv) {
          const v = (d.batt_mv / 1000.0).toFixed(2);
          document.getElementById('txtBatt').textContent = v + ' V';
          const pct = Math.max(0, Math.min(100, Math.round(((d.batt_mv - 10000)/2600)*100)));
          document.getElementById('fillBatt').style.width = pct + '%';
        }
      }).catch(() => {
        document.getElementById('dotLink').className = 'dot lost';
        document.getElementById('txtLink').textContent = 'LOST';
      });
    }, 600);
  </script>
</body>
</html>
)rawliteral";

// ==============================================================================================
// 5. HARDWARE SERIAL COMMUNICATIONS (TRANSMITTER & TELEMETRY PARSER)
// ==============================================================================================
uint8_t computeXor(const char* data, size_t len) {
    uint8_t chk = 0;
    for (size_t i = 0; i < len; i++) chk ^= (uint8_t)data[i];
    return chk;
}

void sendFramedToMain(const char* payload) {
    uint8_t chk = computeXor(payload, strlen(payload));
    char packet[90];
    snprintf(packet, sizeof(packet), "<%s*%02X>\n", payload, chk);
    Serial.print(packet);
}

void pollTelemetryFromMain() {
    static char buf[100];
    static uint8_t idx = 0;
    static bool inFrame = false;

    while (Serial.available() > 0) {
        char c = (char)Serial.read();

        if (c == '<') { inFrame = true; idx = 0; continue; }
        if (c == '>') {
            if (inFrame && idx > 0) {
                buf[idx] = '\0';
                const char* star = strrchr(buf, '*');
                if (star) {
                    size_t pLen = star - buf;
                    uint8_t expectedChk = computeXor(buf, pLen);
                    uint8_t receivedChk = (uint8_t)strtol(star + 1, nullptr, 16);
                    if (expectedChk == receivedChk && strncmp(buf, "TLM:", 4) == 0) {
                        int mv = 0, flg = 0;
                        float b = 0, s = 0, el = 0, g = 0;
                        if (sscanf(buf + 4, "%d,%d,%f,%f,%f,%f", &mv, &flg, &b, &s, &el, &g) >= 2) {
                            telemetry.battMv = (uint16_t)mv;
                            telemetry.statusFlags = (uint8_t)flg;
                            telemetry.baseDeg = b;
                            telemetry.shoulderDeg = s;
                            telemetry.elbowDeg = el;
                            telemetry.gripperDeg = g;
                            telemetry.lastReceivedMs = millis();
                        }
                    }
                }
            }
            inFrame = false;
            idx = 0;
            continue;
        }
        if (inFrame && idx < sizeof(buf) - 1) {
            buf[idx++] = c;
        } else {
            inFrame = false;
            idx = 0;
        }
    }
}

// ==============================================================================================
// 6. HTTP REST ENDPOINTS & MJPEG VIDEO STREAM HANDLERS
// ==============================================================================================
static esp_err_t indexHandler(httpd_req_t *req) {
    httpd_resp_set_type(req, "text/html");
    return httpd_resp_send(req, INDEX_HTML, HTTPD_RESP_USE_STRLEN);
}

static esp_err_t streamHandler(httpd_req_t *req) {
    camera_fb_t *fb = nullptr;
    esp_err_t res = ESP_OK;
    char part_buf[64];

    res = httpd_resp_set_type(req, _STREAM_CONTENT_TYPE);
    if (res != ESP_OK) return res;

    httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");

    while (true) {
        fb = esp_camera_fb_get();
        if (!fb) { res = ESP_FAIL; break; }

        size_t hlen = snprintf(part_buf, sizeof(part_buf), _STREAM_PART, fb->len);
        res = httpd_resp_send_chunk(req, _STREAM_BOUNDARY, strlen(_STREAM_BOUNDARY));
        if (res == ESP_OK) res = httpd_resp_send_chunk(req, part_buf, hlen);
        if (res == ESP_OK) res = httpd_resp_send_chunk(req, (const char *)fb->buf, fb->len);

        esp_camera_fb_return(fb);
        fb = nullptr;

        if (res != ESP_OK) break;
        vTaskDelay(pdMS_TO_TICKS(10));
    }
    return res;
}

static esp_err_t cmdHandler(httpd_req_t *req) {
    char q[64], dir[8] = "S", spd[8] = "180";
    if (httpd_req_get_url_query_str(req, q, sizeof(q)) == ESP_OK) {
        httpd_query_key_value(q, "dir", dir, sizeof(dir));
        httpd_query_key_value(q, "spd", spd, sizeof(spd));
    }
    char payload[32];
    snprintf(payload, sizeof(payload), "DIR:%c,%s", dir[0], spd);
    sendFramedToMain(payload);

    httpd_resp_set_type(req, "application/json");
    httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
    return httpd_resp_send(req, "{\"status\":\"ok\"}", HTTPD_RESP_USE_STRLEN);
}

static esp_err_t armHandler(httpd_req_t *req) {
    char q[100], b[8]="90", sh[8]="90", el[8]="45", gr[8]="0";
    if (httpd_req_get_url_query_str(req, q, sizeof(q)) == ESP_OK) {
        httpd_query_key_value(q, "base", b, sizeof(b));
        httpd_query_key_value(q, "shoulder", sh, sizeof(sh));
        httpd_query_key_value(q, "elbow", el, sizeof(el));
        httpd_query_key_value(q, "grip", gr, sizeof(gr));
    }
    char payload[48];
    snprintf(payload, sizeof(payload), "ARM:%s,%s,%s,%s", b, sh, el, gr);
    sendFramedToMain(payload);

    httpd_resp_set_type(req, "application/json");
    httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
    return httpd_resp_send(req, "{\"status\":\"ok\"}", HTTPD_RESP_USE_STRLEN);
}

static esp_err_t presetHandler(httpd_req_t *req) {
    char q[32], idStr[8] = "0";
    if (httpd_req_get_url_query_str(req, q, sizeof(q)) == ESP_OK) {
        httpd_query_key_value(q, "id", idStr, sizeof(idStr));
    }
    char payload[16];
    snprintf(payload, sizeof(payload), "PST:%s", idStr);
    sendFramedToMain(payload);

    httpd_resp_set_type(req, "application/json");
    httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
    return httpd_resp_send(req, "{\"status\":\"ok\"}", HTTPD_RESP_USE_STRLEN);
}

static esp_err_t stopHandler(httpd_req_t *req) {
    sendFramedToMain("STP:0");
    httpd_resp_set_type(req, "application/json");
    httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
    return httpd_resp_send(req, "{\"status\":\"stopped\"}", HTTPD_RESP_USE_STRLEN);
}

static esp_err_t statusHandler(httpd_req_t *req) {
    char resp[140];
    bool linkOk = (millis() - telemetry.lastReceivedMs < 1200);
    snprintf(resp, sizeof(resp),
             "{\"batt_mv\":%u,\"flags\":%u,\"base\":%.1f,\"shoulder\":%.1f,\"elbow\":%.1f,\"grip\":%.1f,\"link_ok\":%s}",
             telemetry.battMv, telemetry.statusFlags, telemetry.baseDeg, telemetry.shoulderDeg, telemetry.elbowDeg, telemetry.gripperDeg,
             linkOk ? "true" : "false");

    httpd_resp_set_type(req, "application/json");
    httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
    return httpd_resp_send(req, resp, HTTPD_RESP_USE_STRLEN);
}

void startHttpServer() {
    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    config.server_port = 80;
    config.ctrl_port = 32768;
    config.max_uri_handlers = 10;

    if (httpd_start(&httpServer, &config) == ESP_OK) {
        httpd_uri_t uIndex  = { .uri = "/",       .method = HTTP_GET, .handler = indexHandler,  .user_ctx = nullptr };
        httpd_uri_t uStream = { .uri = "/stream", .method = HTTP_GET, .handler = streamHandler, .user_ctx = nullptr };
        httpd_uri_t uCmd    = { .uri = "/cmd",    .method = HTTP_GET, .handler = cmdHandler,    .user_ctx = nullptr };
        httpd_uri_t uArm    = { .uri = "/arm",    .method = HTTP_GET, .handler = armHandler,    .user_ctx = nullptr };
        httpd_uri_t uPst    = { .uri = "/preset", .method = HTTP_GET, .handler = presetHandler, .user_ctx = nullptr };
        httpd_uri_t uStop   = { .uri = "/stop",   .method = HTTP_GET, .handler = stopHandler,   .user_ctx = nullptr };
        httpd_uri_t uStat   = { .uri = "/status", .method = HTTP_GET, .handler = statusHandler, .user_ctx = nullptr };

        httpd_register_uri_handler(httpServer, &uIndex);
        httpd_register_uri_handler(httpServer, &uStream);
        httpd_register_uri_handler(httpServer, &uCmd);
        httpd_register_uri_handler(httpServer, &uArm);
        httpd_register_uri_handler(httpServer, &uPst);
        httpd_register_uri_handler(httpServer, &uStop);
        httpd_register_uri_handler(httpServer, &uStat);
    }
}

// ==============================================================================================
// 7. ARDUINO SETUP & MAIN LOOP
// ==============================================================================================
void setup() {
    // 1. Hardware UART0 Link to Main ESP32
    Serial.begin(UART_BAUD_RATE);

    // 2. Disable High-Power Flash LED
    pinMode(FLASH_LED_PIN, OUTPUT);
    digitalWrite(FLASH_LED_PIN, LOW);

    // 3. Configure OV2640 Camera
    camera_config_t config;
    config.ledc_channel = LEDC_CHANNEL_0;
    config.ledc_timer   = LEDC_TIMER_0;
    config.pin_d0       = Y2_GPIO_NUM;
    config.pin_d1       = Y3_GPIO_NUM;
    config.pin_d2       = Y4_GPIO_NUM;
    config.pin_d3       = Y5_GPIO_NUM;
    config.pin_d4       = Y6_GPIO_NUM;
    config.pin_d5       = Y7_GPIO_NUM;
    config.pin_d6       = Y8_GPIO_NUM;
    config.pin_d7       = Y9_GPIO_NUM;
    config.pin_xclk     = XCLK_GPIO_NUM;
    config.pin_pclk     = PCLK_GPIO_NUM;
    config.pin_vsync    = VSYNC_GPIO_NUM;
    config.pin_href     = HREF_GPIO_NUM;
    config.pin_sccb_sda = SIOD_GPIO_NUM;
    config.pin_sccb_scl = SIOC_GPIO_NUM;
    config.pin_pwdn     = PWDN_GPIO_NUM;
    config.pin_reset    = RESET_GPIO_NUM;
    config.xclk_freq_hz = 20000000;
    config.pixel_format = PIXFORMAT_JPEG;
    config.grab_mode    = CAMERA_GRAB_WHEN_EMPTY;
    config.fb_location  = CAMERA_FB_IN_PSRAM;

    if (psramFound()) {
        config.frame_size   = FRAMESIZE_VGA;   // 640 x 480
        config.jpeg_quality = 12;              // Quality scale 0-63 (lower = sharper)
        config.fb_count     = 2;
    } else {
        config.frame_size   = FRAMESIZE_QVGA;  // 320 x 240 fallback
        config.jpeg_quality = 15;
        config.fb_count     = 1;
        config.fb_location  = CAMERA_FB_IN_DRAM;
    }

    esp_err_t err = esp_camera_init(&config);
    if (err != ESP_OK) {
        pinMode(33, OUTPUT); // Small red onboard LED blinks if camera init fails
        while (true) {
            digitalWrite(33, !digitalRead(33));
            delay(150);
        }
    }

    // 4. Start Wi-Fi (AP Hotspot or Station Router Mode)
    if (WIFI_MODE_AP) {
        WiFi.mode(WIFI_AP);
        WiFi.softAP(AP_SSID, AP_PASSWORD);
        Serial.println(F("[WIFI] Standalone AP active: ROVER-INSPECTION-AP -> 192.168.4.1"));
    } else {
        WiFi.mode(WIFI_STA);
        WiFi.begin(STA_SSID, STA_PASSWORD);
        Serial.print(F("[WIFI] Connecting to Home/Lab Router"));
        uint32_t tStart = millis();
        while (WiFi.status() != WL_CONNECTED && millis() - tStart < 15000) {
            delay(500);
            Serial.print(F("."));
        }
        if (WiFi.status() == WL_CONNECTED) {
            Serial.print(F("\n[WIFI] Connected! Open dashboard at: http://"));
            Serial.println(WiFi.localIP());
        } else {
            // Automatic fallback if router fails
            WiFi.mode(WIFI_AP);
            WiFi.softAP(AP_SSID, AP_PASSWORD);
            Serial.println(F("\n[WIFI] Router timeout! Fallback to AP -> 192.168.4.1"));
        }
    }

    // 5. Start Port 80 Web Server
    startHttpServer();
}

void loop() {
    // Continuously read telemetry frames from Main ESP32
    pollTelemetryFromMain();
    delay(5);
}
