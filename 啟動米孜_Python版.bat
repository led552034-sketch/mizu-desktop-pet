@echo off
cd /d "%~dp0"
python --version >nul 2>&1
if %errorlevel% neq 0 (
    start "" powershell.exe -NoProfile -ExecutionPolicy Bypass -Sta -WindowStyle Hidden -File "%~dp0mizu_pet.ps1"
    exit /b 0
)
python -c "import PyQt6" >nul 2>&1
if %errorlevel% neq 0 (
    python -m pip install PyQt6 >nul 2>&1
)
start "" pythonw "%~dp0mizu_pet.py"
