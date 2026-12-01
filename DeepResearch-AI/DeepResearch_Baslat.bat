@echo off
title DeepResearch AI
cd /d "%~dp0"

python -c "import ddgs" 2>nul
if errorlevel 1 (
    echo [Bilgi] Web arama paketi ddgs kontrol ediliyor...
    python -m pip install --no-input --timeout 10 ddgs || echo [Uyari] ddgs kurulamadi, yerlesik arama motorlari ile devam ediliyor...
)

python launch_app.py
if errorlevel 1 (
    echo.
    echo Uygulama baslatilirken bir hata olustu.
    pause
)
pause
