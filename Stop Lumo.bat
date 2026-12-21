@echo off
REM Stop LumoPet only (the pet + its ambient daemon), not every python process.
setlocal
taskkill /f /fi "WINDOWTITLE eq LumoPet" >nul 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe' or Name='python.exe'\" | Where-Object { $_.CommandLine -like '*lumopet.py*' -or $_.CommandLine -like '*ambient_daemon.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }" >nul 2>&1
echo LumoPet stopped.
timeout /t 2 >nul
