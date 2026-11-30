$ErrorActionPreference = "Stop"
$VenvPython = Join-Path $env:LOCALAPPDATA "RepairCoachAI\venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    Write-Host "Sanal ortam bulunamadı, oluşturuluyor: $env:LOCALAPPDATA\RepairCoachAI\venv"
    py -3.12 -m venv (Join-Path $env:LOCALAPPDATA "RepairCoachAI\venv")
    & $VenvPython -m pip install --retries 0 --timeout 5 -r (Join-Path $PSScriptRoot "requirements.txt")
}

& $VenvPython -m streamlit run (Join-Path $PSScriptRoot "app.py")
