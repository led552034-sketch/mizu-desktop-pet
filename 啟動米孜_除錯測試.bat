@echo off
cd /d "%~dp0"
echo ===================================================
echo Starting Mizu Desktop Pet in console mode...
echo ===================================================
powershell.exe -NoProfile -ExecutionPolicy Bypass -Sta -File "%~dp0mizu_pet.ps1"
if %errorlevel% neq 0 (
    echo.
    echo [Error] Program stopped with error code: %errorlevel%
    pause
)
