@echo off
REM LumoPet launcher. Safe to double-click; only starts one copy.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0is_running.ps1"
if %errorlevel%==0 (
  echo LumoPet is already running.
  timeout /t 2 >nul
  exit /b
)
start "" pythonw.exe lumopet.py
