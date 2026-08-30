@echo off
cd /d "%~dp0"
py wheel_monitor.py
if errorlevel 1 pause
