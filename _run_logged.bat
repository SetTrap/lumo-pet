@echo off
cd /d "%~dp0"
python lumopet.py > run_log.txt 2>&1
