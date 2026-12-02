# 100% Free-Tier Cloudflare Workers Static Assets & Quick Tunnel Guide

This guide explains how to host the **Rover Command Center** dashboard completely on **Cloudflare's free tier** (**Cloudflare Workers Static Assets** via Wrangler + **Cloudflare Quick Tunnel**) with **$0/month** infrastructure costs.

---

## 1. Architecture Overview (Free Plan)

- **Frontend (`React + Vite 6`) -> Cloudflare Workers Static Assets (Free):**
  - Connected to `joydip8927414/bomb-disposal-robot` (`main` branch), root `robotic-car-controller/frontend`.
  - Configured explicitly via `frontend/wrangler.jsonc` (`assets.directory = "./dist"`, `not_found_handling = "single-page-application"`).
- **Backend (`Flask + OpenCV + PyTorch + YOLO26n + SQLite`) -> Local LAN Host + Cloudflare Quick Tunnel (`cloudflared`):**
  - Stays on your local PC/laptop (or future Raspberry Pi) on the same Wi-Fi as the ESP32-CAM (`CAMERA_URL=http://10.214.228.107:81/stream`).
  - **Why not deploy `backend/` inside Cloudflare Workers?**
    - Cloudflare Workers run in `128 MB` Wasm isolates and cannot run native `torch`, `ultralytics`, `opencv-python`, or reach private LAN IPs (`10.214.228.107`).

---

## 2. Cloudflare Workers Build & Deploy Settings

Configure your Cloudflare Worker Git build with:

- **Repository:** `joydip8927414/bomb-disposal-robot`
- **Production branch:** `main`
- **Root directory / Path:** `robotic-car-controller/frontend`
- **Build command:** `npm run build`
- **Deploy command:** `npx wrangler deploy`
- **Environment variables:**
  - `VITE_API_URL` = `http://localhost:5000` *(initial fallback; updated at runtime with `?api=` or Settings)*

---

## 3. Configure Backend CORS (`robotic-car-controller/backend/.env`)

Once Cloudflare gives you your actual Workers deployment URL, add it to `backend/.env` alongside `localhost:5173` (no trailing slash, no wildcard `*`):

```env
CAMERA_URL=http://10.214.228.107:81/stream
HOST=127.0.0.1
PORT=5000
FRONTEND_URL=<your-actual-cloudflare-workers-url>
CORS_ORIGINS=<your-actual-cloudflare-workers-url>,http://localhost:5173,http://127.0.0.1:5173
```

---

## 4. Daily Free-Mode Launch Workflow (Zero Rebuilds on Tunnel Restart)

1. Install `cloudflared` once (free, no credit card):
   ```powershell
   winget install --id Cloudflare.cloudflared
   ```
2. Start the Flask backend (`robotic-car-controller/start_backend.bat`).
3. Start the free Quick Tunnel (`robotic-car-controller/start_cloudflare_tunnel.bat`), which runs:
   ```powershell
   cloudflared tunnel --protocol http2 --url http://127.0.0.1:5000
   ```
4. Copy the generated HTTPS URL (e.g., `https://random-words-here.trycloudflare.com`).
5. Connect the dashboard **without rebuilding Cloudflare Workers**:
   - **Method A (1-Click URL):** Open `https://<your-worker-url>/?api=https://random-words-here.trycloudflare.com` (stored in `localStorage` and cleaned from the URL bar).
   - **Method B (In-App Settings):** Open **Settings -> System & Cloudflare Tunnel Endpoint** (or Quick Settings modal), paste the URL, and click **Connect URL**.

---

## 5. Stream Stability & Manual Cleanup Checklist

- **Automatic MJPEG Recovery:** Cloudflare reverse proxy connections reset idle/long-lived HTTP streams around `~100–125s`. `CameraFeed.jsx` automatically reloads `streamReloadKey` after `1.5s` on stream error while the camera remains connected.
- **Verification Before Removing Any Legacy Deployment:**
  1. Confirm `https://<your-worker-url>/?api=https://<tunnel>.trycloudflare.com` shows `Server: ONLINE` and `Socket: LIVE` (`wss://` in DevTools Network).
  2. Confirm raw and YOLO26-processed streams load, Camera ON/OFF & Zoom work, and Mecanum/Arm simulation controls respond normally.
  3. Delete any obsolete external frontend deployment manually from its provider dashboard once verified.
