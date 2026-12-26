#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

setup_python_pkg() {
  local dir="$1"
  echo "==> Setting up $dir"
  cd "$ROOT/$dir"
  python3 -m venv .venv
  # shellcheck disable=SC1091
  source .venv/bin/activate
  pip install -U pip
  pip install -r requirements.txt
  if [[ -f .env.example && ! -f .env ]]; then
    cp .env.example .env
  fi
}

setup_python_pkg server
setup_python_pkg agent
echo "Done. Run: ./scripts/run-server.sh and ./scripts/run-agent.sh onboard"