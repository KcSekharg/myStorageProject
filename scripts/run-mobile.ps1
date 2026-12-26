$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location (Join-Path $Root "mobile")
if (-not (Test-Path node_modules)) {
    npm install
}
if ((Test-Path .env.example) -and -not (Test-Path .env)) {
    Copy-Item .env.example .env
    Write-Host "Created mobile/.env — set EXPO_PUBLIC_SERVER_URL to your LAN IP"
}
npm start