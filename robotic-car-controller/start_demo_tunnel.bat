@echo off
echo ===============================================================
echo   CLOUDFLARE FREE TUNNEL - ISOLATED ONLINE DEMO SERVICE (:5050)
echo ===============================================================
echo.

where cloudflared >nul 2>&1
if errorlevel 1 (
    echo [ERROR] 'cloudflared' CLI not found. Install via:
    echo   winget install --id Cloudflare.cloudflared
    pause
    exit /b 1
)

echo Exposing ONLY the isolated read-only demo service on http://127.0.0.1:5050
echo (The robotic backend on :5000 and ESP32-CAM remain strictly private.)
echo.
cloudflared tunnel --protocol http2 --url http://127.0.0.1:5050
