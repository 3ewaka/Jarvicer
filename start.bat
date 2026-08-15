@echo off
cd /d "%~dp0"
if not exist "venv\Scripts\pythonw.exe" (
    python -m venv venv
)
start "" "venv\Scripts\pythonw.exe" main.py
