# 100% Free-Tier Cloudflare Hosting & Vercel Cutover Guide

This guide explains how to host the **Rover Command Center** dashboard completely on **Cloudflare's free tier** (**Cloudflare Pages** + **Cloudflare Quick Tunnel**) and retire Vercel with **$0/month** infrastructure costs.

---

## 1. Architecture Overview (Free Plan)

- **Frontend (`React + Vite`) -> Cloudflare Pages (Free):**
  - Connected directly to `joydip8927414/bomb-disposal-robot` (`main` branch).
  - Unlimited free static bandwidth and automatic HTTPS.
- **Backend (`Flask + OpenCV + PyTorch + YOLO26n + SQLite`) -> Local LAN Host + Cloudflare Quick Tunnel (`cloudflared`):**
  - Stays on your local PC/laptop (or future Raspberry Pi) on the same Wi-Fi as the ESP32-CAM (`CAMERA_URL=http://10.214.228.107:81/stream`).
  - **Why not deploy `backend/` to Render/Cloudflare Workers?**
    - Cloudflare Workers run in `128 MB` Wasm isolates and cannot run native `torch`, `ultralytics`, `opencv-python`, or reach private LAN IPs (`10.214.228.107`).
    - Free cloud VMs sleep, OOM on PyTorch (`512 MB` RAM limits), and cannot pull your local ESP32-CAM stream without a tunnel anyway.

---

## 2. Deploy Frontend to Cloudflare Pages (Free)

1. Open **Cloudflare Dashboard -> Workers & Pages -> Create -> Pages -> Connect to Git**.
2. Select repository: `joydip8927414/bomb-disposal-robot`.
3. Configure build settings:
   - **Production branch:** `main`
   - **Root directory:** `robotic-car-controller/frontend`
   - **Build command:** `npm run build`
   - **Build output directory:** `dist`
4. Add environment variables in **Settings -> Environment variables**:
   - `VITE_API_URL` = `http://localhost:5000` *(initial fallback; updated at runtime with `?api=` or Settings)*
5. Deploy. Your site will be live at `https://<your-project>.pages.dev` (for example `https://bomb-disposal-robot.pages.dev`).
   - Direct path refreshes are handled cleanly by `frontend/public/_redirects` (`/* /index.html 200`).

---

## 3. Configure Backend CORS (`robotic-car-controller/backend/.env`)

Update `backend/.env` on your local machine so Flask REST & Socket.IO allow your Cloudflare Pages URL alongside local Vite dev:

```env
CAMERA_URL=http://10.214.228.107:81/stream
HOST=127.0.0.1
PORT=5000
FRONTEND_URL=https://<your-project>.pages.dev
CORS_ORIGINS=https://<your-project>.pages.dev,http://localhost:5173
# Optional: allow Cloudflare Pages preview branch deployments too
CORS_ORIGIN_REGEX=^https://[a-z0-9-]+\.<your-project>\.pages\.dev$
```

> During cutover, you may keep `https://bomb-disposal-robot.vercel.app` inside `CORS_ORIGINS`, then remove it once you delete the Vercel project.

---

## 4. Daily Free-Mode Launch Workflow (Zero Rebuilds on Tunnel Restart)

1. Install `cloudflared` once (free, no credit card):
   ```powershell
   winget install --id Cloudflare.cloudflared
   ```
2. Start the Flask backend (`robotic-car-controller/start_backend.bat`).
3. Start the free Quick Tunnel (`robotic-car-controller/start_cloudflare_tunnel.bat`), which runs:
   ```powershell
   cloudflared tunnel --url http://127.0.0.1:5000
   ```
4. Copy the generated HTTPS URL (e.g., `https://random-words-here.trycloudflare.com`).
5. Connect the dashboard **without rebuilding Cloudflare Pages**:
   - **Method A (1-Click URL):** Open `https://<your-project>.pages.dev/?api=https://random-words-here.trycloudflare.com` (the app stores it in `localStorage` and cleans `?api=` from the URL bar).
   - **Method B (In-App Settings):** Open **Settings -> System & Cloudflare Tunnel Endpoint** (or Quick Settings modal), paste the URL, and click **Connect URL**.

---

## 5. Stream Stability & Safe Vercel Removal Checklist

- **Automatic MJPEG Recovery:** Cloudflare reverse proxy connections reset idle/long-lived HTTP streams around `~100–125s`. `CameraFeed.jsx` automatically reloads `streamReloadKey` after `1.5s` on stream error while the camera remains connected.
- **Before Deleting Vercel, Verify:**
  1. `https://<your-project>.pages.dev/?api=https://<tunnel>.trycloudflare.com` shows `Server: ONLINE` and `Socket: LIVE` (`wss://` in DevTools Network).
  2. Raw and YOLO26-processed streams load and recover cleanly after `>2` minutes.
  3. Camera ON/OFF, Preview Zoom, Light/Dark/System theme, and Mecanum/Arm simulation controls respond normally.
  4. Remove `https://bomb-disposal-robot.vercel.app` from `backend/.env` and delete the Vercel project.
