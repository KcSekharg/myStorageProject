#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/agent"
# shellcheck disable=SC1091
source .venv/bin/activate
exec python -m agent.cli "$@"