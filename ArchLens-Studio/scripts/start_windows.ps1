$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot
Set-Location $RootDir

docker compose up --build -d
Write-Host "ArchLens Studio running at http://localhost:8000"
