@echo off
title Robotics Backend Server (Flask 5000)
color 0a
cd /d "%~dp0backend"
echo Starting Robotics Flask Backend Server (venv)...
if exist "venv\Scripts\python.exe" (
    "venv\Scripts\python.exe" app.py
) else (
    "C:\Users\joydi\AppData\Local\Python\bin\python.exe" app.py
)
pause
