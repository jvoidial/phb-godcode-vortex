#!/usr/bin/env bash
# Update phb_url.json in the companion repo with the current tunnel URL.
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
TARGET="${PHB_URL_REPO:-$HOME/spirit-guide-token}"
cd "$ROOT" || exit 1
TUNNEL_URL="$(grep -o 'https://[a-zA-Z0-9.-]*\.trycloudflare\.com' cloudflared.log 2>/dev/null | tail -1)"
if [ -z "$TUNNEL_URL" ]; then
  echo "[$(date)] No tunnel URL yet."
  exit 0
fi
if [ ! -d "$TARGET" ]; then
  echo "[$(date)] Companion repo not found at $TARGET (set PHB_URL_REPO)." >&2
  exit 1
fi
cd "$TARGET" || exit 1
printf '{"url": "%s/gcs/network_state.json"}\n' "$TUNNEL_URL" > phb_url.json
git add phb_url.json
git commit -m "Update PHB tunnel URL" 2>/dev/null || true
git push
echo "[$(date)] Updated PHB URL: $TUNNEL_URL"
