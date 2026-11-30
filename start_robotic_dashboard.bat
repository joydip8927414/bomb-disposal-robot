@echo off
title Robotics Command Center Launcher
color 0b
echo =========================================================================
echo    ROBOTICS COMMAND CENTER — FULL-STACK LAUNCHER
echo =========================================================================
echo.
cd /d "%~dp0robotic-car-controller"
call start_all.bat
