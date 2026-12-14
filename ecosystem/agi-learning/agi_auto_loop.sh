#!/usr/bin/env bash
# Periodic AGI and wealth cycles. External repos are optional.
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/../.." && pwd)"
if command -v python3 >/dev/null 2>&1; then
  PYTHON=python3
else
  PYTHON=python
fi
echo "🧠 AGI AUTO-LOOP ACTIVATED"
while true; do
  echo "$(date): AGI cycle running..."
  [ -f "$ROOT/ecosystem/agi-learning/agi_brain_update.py" ] \
    && "$PYTHON" "$ROOT/ecosystem/agi-learning/agi_brain_update.py" 2>/dev/null
  [ -f "$HOME/eco-warrior/auto-rich/auto_rich.py" ] \
    && "$PYTHON" "$HOME/eco-warrior/auto-rich/auto_rich.py" 2>/dev/null
  echo "$(date): Cycle complete. Sleeping 1 hour..."
  sleep 3600
done
