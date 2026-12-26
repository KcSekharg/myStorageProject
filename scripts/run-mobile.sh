#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/mobile"
if [[ ! -d node_modules ]]; then
  npm install
fi
if [[ -f .env.example && ! -f .env ]]; then
  cp .env.example .env
  echo "Created mobile/.env — set EXPO_PUBLIC_SERVER_URL to your LAN IP"
fi
exec npm start