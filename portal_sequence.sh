#!/usr/bin/env sh
cd "$(dirname "$0")"
echo "🌌 PHB Portal Opening - Full System"
if command -v python3 >/dev/null 2>&1; then
  python3 phb_godcode_vortex.py
else
  python phb_godcode_vortex.py
fi
