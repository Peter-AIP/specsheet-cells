@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo Install the dependencies in .venv first. See README.md.
    pause
    exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" specsheet.py %*
