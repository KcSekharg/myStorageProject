#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/server"
# shellcheck disable=SC1091
source .venv/bin/activate
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8000}"
WORKERS="${WORKERS:-1}"
RELOAD="${RELOAD:-1}"

if [[ "$RELOAD" == "1" ]]; then
  exec uvicorn app.main:app --reload --host "$HOST" --port "$PORT"
else
  exec uvicorn app.main:app --host "$HOST" --port "$PORT" --workers "$WORKERS"
fi