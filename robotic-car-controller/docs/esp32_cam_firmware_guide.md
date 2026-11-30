# ESP32-CAM Wide-View Configuration & Firmware Guide

This guide explains how to configure the AI-Thinker ESP32-CAM for a wider, clearer field of view and clean integration with the **Rover Command Center** backend and dashboard.

---

## 1. Software vs. Hardware Field of View (FOV)

- **Preview Zoom in the Dashboard (`50%` – `200%`):** Applies CSS scaling **only to the frontend preview element** while preserving the full raw and YOLO26-annotated frame proportions (`object-fit: contain`).
  - **Important:** Zooming out below `100%` reduces the displayed preview box size inside the frame container; it **cannot** expand the physical camera lens Field of View (FOV).
- **True Wide-View Capture Requires Optical or Sensor Frame-Size Configuration:**
  1. **Sensor Frame Size (`FRAMESIZE_VGA` / `FRAMESIZE_SVGA`):** Avoid downsampling or window-cropping modes in firmware when higher spatial coverage or detail is desired.
  2. **Physical Lens Choice:** The standard stock OV2640 lens (`~66°` FOV) has a relatively narrow cone. Replacing it with an **OV2640 120°–160° M12 wide-angle lens module** is the only way to capture a genuinely wider physical viewing angle.
  3. **Rover Mounting Position:** Mounting the ESP32-CAM slightly elevated (`12–18 cm` above deck) with a `10°–15°` downward pitch maximizes visible floor area ahead of the rover.

---

## 2. Firmware Comparison in This Workspace

1. **Repo Firmware (`firmware/esp32_cam_all_in_one/esp32_cam_all_in_one.ino`):**
   - Port `80` MJPEG server (`/stream`).
   - Automatically selects `FRAMESIZE_VGA` (`640x480`) when `psramFound()` is `true`, otherwise `FRAMESIZE_QVGA` (`320x240`), with `jpeg_quality = 12` (ESP32 scale `0–63`, lower = higher quality).
   - Lightweight single-endpoint AP/STA firmware — **does not expose a `/control` runtime HTTP handler** unless added.
2. **Arduino `CameraWebServer` Example (e.g. `http://10.214.228.107:81/stream`):**
   - Stream server runs on port `81` (`/stream`), while runtime sensor controls run on port `80` (`/control?var=framesize&val=...`).
   - When the Rover Command Center backend receives a resolution change (`QVGA`, `VGA`, `SVGA`) via `POST /api/camera/settings`, it attempts an optional best-effort `/control` HTTP request (`var=framesize`, `var=quality`) with a short 2-second timeout while always updating local encoding settings safely.

---

## 3. Recommended Arduino `CameraWebServer` Wide-View Settings

In your Arduino ESP32-CAM sketch (`CameraWebServer` or `esp32_cam_all_in_one.ino`):

```cpp
// Recommended wide/clear baseline for AI-Thinker OV2640 with PSRAM
config.frame_size = FRAMESIZE_VGA;   // 640x480 (6: QVGA=5, VGA=8, SVGA=9 in CameraWebServer framesize enum)
config.jpeg_quality = 12;            // 10-15 balances sharp YOLO26 edges & Wi-Fi latency
config.fb_count = 2;                 // Double buffering (requires PSRAM)
config.grab_mode = CAMERA_GRAB_LATEST; // Prevent stale buffered frame lag
```

### Checking Runtime Sensor Configuration via Sensor Pointer (`esp_camera_sensor_get()`)

```cpp
sensor_t * s = esp_camera_sensor_get();
if (s != NULL) {
  s->set_framesize(s, FRAMESIZE_VGA); // 640x480 full sensor readout
  s->set_quality(s, 12);
  s->set_hmirror(s, 0);               // Adjust 0/1 based on chassis mount orientation
  s->set_vflip(s, 0);                 // Adjust 0/1 if mounted upside-down
  s->set_aec2(s, 1);                  // Improve indoor/classroom exposure balance
}
```

> **Note:** On `FRAMESIZE_SVGA` (`800x600`) over Wi-Fi, latency increases compared to `VGA` (`640x480`) or `QVGA` (`320x240`). For real-time YOLO26n inference on CPU, **`FRAMESIZE_VGA` (`640x480`)** with `jpeg_quality = 12` (firmware) and backend `inference_size = 320` or `416` provides the best balance of field coverage and frame rate.
