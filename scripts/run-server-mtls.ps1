$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location (Join-Path $Root "server")

$Cert = if ($env:SSL_CERTFILE) { $env:SSL_CERTFILE } else { "$Root/certs/server.pem" }
$Key = if ($env:SSL_KEYFILE) { $env:SSL_KEYFILE } else { "$Root/certs/server-key.pem" }
$Ca = if ($env:SSL_CA_CERTS) { $env:SSL_CA_CERTS } else { "$Root/certs/ca.pem" }
$HostAddr = if ($env:HOST) { $env:HOST } else { "0.0.0.0" }
$Port = if ($env:PORT) { $env:PORT } else { "8443" }

if (-not (Test-Path $Cert)) { Write-Error "Missing $Cert — generate dev certs or set SSL_CERTFILE" }

& .\.venv\Scripts\uvicorn.exe app.main:app --host $HostAddr --port $Port `
  --ssl-certfile $Cert --ssl-keyfile $Key --ssl-ca-certs $Ca --ssl-cert-reqs 2