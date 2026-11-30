@echo off
title Robotics Command Center - Full Stack Launcher
color 0b
echo =========================================================================
echo    ROBOTICS COMMAND CENTER — REACT + FLASK FULL-STACK LAUNCHER
echo =========================================================================
echo.
echo Starting Python Flask Backend (venv) on port 5000...
start "Robotics Backend (Flask:5000)" "%~dp0start_backend.bat"

echo Starting React Vite Frontend on port 5173...
start "Robotics Frontend (Vite:5173)" "%~dp0start_frontend.bat"

echo.
echo Both servers are launching!
echo Frontend will be accessible at: http://localhost:5173
echo Backend API will be accessible at: http://localhost:5000
echo.
echo Launching your browser to http://localhost:5173 in 4 seconds...
timeout /t 4 /nobreak >nul
start "" "http://localhost:5173"
