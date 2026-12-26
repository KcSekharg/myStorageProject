# Build Windows agent bundle (PyInstaller one-folder). Sign MSI separately for production.
$ErrorActionPreference = "Stop"
$Root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$AgentDir = Join-Path $Root "agent"
Set-Location $AgentDir

if (-not (Test-Path ".venv")) {
  python -m venv .venv
}
& .\.venv\Scripts\pip.exe install -q -r requirements.txt pyinstaller

& .\.venv\Scripts\pyinstaller.exe --noconfirm --onefile --name CrowdStorageAgent `
  --hidden-import=agent.runner agent/cli.py

$Out = Join-Path $Root "dist" "CrowdStorageAgent"
New-Item -ItemType Directory -Force -Path $Out | Out-Null
Copy-Item dist\CrowdStorageAgent.exe $Out\
Write-Host "Built $Out\CrowdStorageAgent.exe — wrap with WiX/Advanced Installer for MSI"