@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Get-Process | Where-Object { $_.MainWindowTitle -like '*Mizi*' } | Stop-Process -Force" >nul 2>nul
taskkill /F /IM python.exe /FI "WINDOWTITLE eq *Mizi*" >nul 2>nul
taskkill /F /IM pythonw.exe /FI "WINDOWTITLE eq *Mizi*" >nul 2>nul
wmic process where "commandline like '%%mizi_pet.ps1%%'" call terminate >nul 2>nul
exit /b 0
