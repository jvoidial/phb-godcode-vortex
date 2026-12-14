#!/usr/bin/env bash
# Legacy auto-service: static state server plus Cloudflare tunnel.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
cd "$ROOT"
BIND="${PHB_BIND:-127.0.0.1}"
PORT="${PHB_PORT:-8000}"
if command -v python3 >/dev/null 2>&1; then
  PYTHON=python3
else
  PYTHON=python
fi

serve() {
  while true; do
    echo "[$(date)] Starting HTTP server on $BIND:$PORT..."
    "$PYTHON" -m http.server "$PORT" --bind "$BIND"
    echo "[$(date)] HTTP server stopped. Restarting in 5s..."
    sleep 5
  done
}

tunnel() {
  if ! command -v cloudflared >/dev/null 2>&1; then
    echo "[$(date)] cloudflared not found; tunnel disabled." >&2
    return 0
  fi
  while true; do
    echo "[$(date)] Starting Cloudflare tunnel..."
    cloudflared tunnel --url "http://127.0.0.1:$PORT"
    echo "[$(date)] Tunnel stopped. Restarting in 5s..."
    sleep 5
  done
}

serve &
HTTP_PID=$!
tunnel &
TUNNEL_PID=$!
trap 'kill "$HTTP_PID" "$TUNNEL_PID" 2>/dev/null' EXIT
wait
