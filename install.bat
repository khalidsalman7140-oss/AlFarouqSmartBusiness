@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Al-Farouq Smart Business: setup ===
where py >nul 2>nul
if errorlevel 1 (echo Python Launcher not found. Install Python 3.11 or 3.12 and enable PATH.& pause& exit /b 1)
py -3.11 -m venv .venv
if errorlevel 1 py -3.12 -m venv .venv
if not exist ".venv\Scripts\python.exe" (echo Could not create virtual environment.& pause& exit /b 1)
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (echo Dependency installation failed.& pause& exit /b 1)
echo Setup completed.
pause
