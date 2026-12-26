$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location (Join-Path $Root "server")

$HostAddr = if ($env:HOST) { $env:HOST } else { "127.0.0.1" }
$Port = if ($env:PORT) { $env:PORT } else { "8000" }
$Reload = if ($env:RELOAD) { $env:RELOAD } else { "1" }

if ($Reload -eq "1") {
    & .\.venv\Scripts\uvicorn.exe app.main:app --reload --host $HostAddr --port $Port
} else {
    $Workers = if ($env:WORKERS) { $env:WORKERS } else { "4" }
    & .\.venv\Scripts\uvicorn.exe app.main:app --host $HostAddr --port $Port --workers $Workers
}