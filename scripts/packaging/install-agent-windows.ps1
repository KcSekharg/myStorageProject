# Install Python agent via setup.ps1 into Program Files (run as Administrator).
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Target = "C:\Program Files\CrowdStorage\agent"
New-Item -ItemType Directory -Force -Path $Target | Out-Null
Copy-Item -Recurse -Force (Join-Path $Root "agent\*") $Target
Set-Location $Root
& (Join-Path $Root "scripts\setup.ps1")
Write-Host "Agent files at $Target — configure .env and register Task Scheduler per docs/AGENT_INSTALL.md"