@echo off
cd /d "%~dp0"
if exist "backend\.venv\Scripts\pythonw.exe" (
    start "" "backend\.venv\Scripts\pythonw.exe" "%~dp0launcher.py"
) else (
    echo Virtual environment not found in backend\.venv
    pause
)
