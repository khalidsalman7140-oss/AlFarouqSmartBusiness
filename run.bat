@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo Run install.bat first.& pause& exit /b 1)
.venv\Scripts\python.exe main.py
if errorlevel 1 (echo Application exited with an error. See console output.& pause)
