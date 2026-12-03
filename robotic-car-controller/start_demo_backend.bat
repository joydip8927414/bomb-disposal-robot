@echo off
title Rover Command Center - Isolated Online Demo Service (:5050)
cd /d "%~dp0demo_backend"
echo Starting Isolated Read-Only Online Demonstration Service (Port 5050)...
if exist "..\backend\venv\Scripts\python.exe" (
    "..\backend\venv\Scripts\python.exe" app.py
) else (
    echo [ERROR] Shared Python venv not found at ..\backend\venv\Scripts\python.exe
    pause
    exit /b 1
)
