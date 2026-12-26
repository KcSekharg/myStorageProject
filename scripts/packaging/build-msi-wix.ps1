# Requires WiX Toolset (candle + light). Run build-msi.ps1 first for the .exe payload.
$ErrorActionPreference = "Stop"
$Root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
& (Join-Path $PSScriptRoot "build-msi.ps1")
$WixDir = $env:WIX
if (-not $WixDir) { Write-Error "Set WIX to WiX install dir (contains candle.exe)" }
$Out = Join-Path $Root "dist" "CrowdStorageAgent"
& "$WixDir\candle.exe" -out "$Out\" (Join-Path $PSScriptRoot "wix\Product.wxs")
& "$WixDir\light.exe" -out "$Out\CrowdStorageAgent-0.5.0.msi" "$Out\Product.wixobj"
Write-Host "MSI: $Out\CrowdStorageAgent-0.5.0.msi (sign with signtool for production)"