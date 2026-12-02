@echo off
echo ========================================================
echo   CLOUDFLARE FREE QUICK TUNNEL - ROVER BACKEND (:5000)
echo ========================================================
echo.

where cloudflared >nul 2>&1
if errorlevel 1 (
    echo [ERROR] 'cloudflared' CLI was not found in PATH.
    echo.
    echo Install it for free in Windows PowerShell:
    echo   winget install --id Cloudflare.cloudflared
    echo.
    echo Or download from:
    echo   https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/
    echo.
    pause
    exit /b 1
)

echo Make sure the Flask backend is already running on http://127.0.0.1:5000
echo (via start_backend.bat).
echo.
echo Once connected below, copy the generated URL:
echo   https://^<random-name^>.trycloudflare.com
echo.
echo Then open your Cloudflare Workers dashboard using:
echo   https://^<your-worker-url^>/?api=https://^<random-name^>.trycloudflare.com
echo or paste it inside Settings -^> Backend API / Tunnel URL.
echo.
cloudflared tunnel --protocol http2 --url http://127.0.0.1:5000
