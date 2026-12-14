#!/usr/bin/env sh
set -e

# Always run from the script's directory.
cd "$(dirname "$0")"

if command -v python3 >/dev/null 2>&1; then
  PYTHON=python3
elif command -v python >/dev/null 2>&1; then
  PYTHON=python
else
  echo "python3 not found. Install Python 3.9+ (Termux: pkg install python)." >&2
  exit 1
fi

echo "PHB Smart Mode Launcher"
echo "------------------------"

# Prefer the modular engine when present.
if [ -d engine ]; then
  echo "→ Modular engine detected. Running: $PYTHON -m engine"
  "$PYTHON" -m engine | tee phb_godcode_vortex_log.txt
  exit 0
fi

# Fall back to the single-file engine.
if [ -f phb_godcode_vortex.py ]; then
  echo "→ Single-file engine detected. Running: $PYTHON phb_godcode_vortex.py"
  "$PYTHON" phb_godcode_vortex.py | tee phb_godcode_vortex_log.txt
  exit 0
fi

echo "✗ ERROR: No engine found."
echo "Expected either:"
echo "  • engine/ directory"
echo "  • phb_godcode_vortex.py"
exit 1
