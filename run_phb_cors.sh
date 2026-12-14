#!/usr/bin/env bash
# Launcher for the PHB CORS server; restarts it if it exits.
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
cd "$ROOT"
if command -v python3 >/dev/null 2>&1; then
  PYTHON=python3
else
  PYTHON=python
fi
while true; do
  echo "🔄 Starting PHB CORS server (secure) at $(date)"
  "$PYTHON" serve_cors_secure.py
  echo "⚠️ Server stopped. Restarting in 5 seconds..."
  sleep 5
done
