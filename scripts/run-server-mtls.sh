#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/server"
CERT="${SSL_CERTFILE:-$ROOT/certs/server.pem}"
KEY="${SSL_KEYFILE:-$ROOT/certs/server-key.pem}"
CA="${SSL_CA_CERTS:-$ROOT/certs/ca.pem}"
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8443}"
exec .venv/bin/uvicorn app.main:app --host "$HOST" --port "$PORT" \
  --ssl-certfile "$CERT" --ssl-keyfile "$KEY" --ssl-ca-certs "$CA" --ssl-cert-reqs 2