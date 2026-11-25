@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\pyinstaller.exe" (echo Install dependencies first.& pause& exit /b 1)
.venv\Scripts\pyinstaller.exe --noconfirm --clean --windowed --name AlFarouqSmartBusiness main.py
echo Build output: dist\AlFarouqSmartBusiness
pause
