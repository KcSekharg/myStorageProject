$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)

function Setup-Pkg($Name) {
    Write-Host "==> Setting up $Name"
    $Dir = Join-Path $Root $Name
    Set-Location $Dir
    python -m venv .venv
    & .\.venv\Scripts\pip.exe install -U pip
    & .\.venv\Scripts\pip.exe install -r requirements.txt
    if ((Test-Path .env.example) -and -not (Test-Path .env)) {
        Copy-Item .env.example .env
    }
}

Setup-Pkg server
Setup-Pkg agent
Write-Host "Done. Use scripts\run-server.ps1 and scripts\run-agent.ps1"