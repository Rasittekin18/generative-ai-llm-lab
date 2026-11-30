@echo off
setlocal
set "PYTHONW=%LOCALAPPDATA%\RepairCoachAI\venv\Scripts\pythonw.exe"
if not exist "%PYTHONW%" (
    echo Sanal ortam bulunamadi: %PYTHONW%
    pause
    exit /b 1
)
start "" "%PYTHONW%" "%~dp0launcher.pyw"
exit /b 0
