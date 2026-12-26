#!/usr/bin/env bash
# Example ops hooks — set BASE_URL and run from cron.
set -euo pipefail
BASE_URL="${BASE_URL:-http://127.0.0.1:8000}"
ADMIN_KEY="${ADMIN_API_KEY:-}"
TASK="${1:-stale-sweep}"
AUTH=()
if [[ -n "$ADMIN_KEY" ]]; then
  AUTH=(-H "X-Admin-Key: $ADMIN_KEY")
fi

case "$TASK" in
  stale-sweep)
    curl -fsS -X POST "${AUTH[@]}" "$BASE_URL/api/v1/agents/internal/stale-sweep"
    ;;
  vest-month)
    curl -fsS -X POST "${AUTH[@]}" "$BASE_URL/api/v1/admin/ledger/vest-month"
    ;;
  rebuild)
    cd "$(dirname "$0")/../server"
    # shellcheck disable=SC1091
    source .venv/bin/activate
    python -m app.cli process-rebuild
    ;;
  prune-heartbeats)
    cd "$(dirname "$0")/../server"
    # shellcheck disable=SC1091
    source .venv/bin/activate
    python -m app.cli prune-heartbeats
    ;;
  *)
    echo "Usage: $0 {stale-sweep|vest-month|prune-heartbeats}" >&2
    exit 1
    ;;
esac
echo