$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot
$Desktop = [Environment]::GetFolderPath("Desktop")
$ShortcutPath = Join-Path $Desktop "ArchLens Studio.lnk"

$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = Join-Path $RootDir "backend\.venv\Scripts\pythonw.exe"
$Shortcut.Arguments = "`"$(Join-Path $RootDir 'launcher.py')`""
$Shortcut.WorkingDirectory = $RootDir
$IconPath = Join-Path $RootDir "assets\archlens.ico"
if (Test-Path $IconPath) {
    $Shortcut.IconLocation = $IconPath
}
$Shortcut.Description = "ArchLens Studio - Codebase Architecture & Agentic Flow Simulator"
$Shortcut.Save()

Write-Host "Desktop shortcut created: $ShortcutPath"
