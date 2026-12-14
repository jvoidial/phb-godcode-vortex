#!/usr/bin/env bash
# Install the PHB God-Code Vortex on Termux, Linux, or macOS.
set -e

say() { printf '[PHB] %s\n' "$*"; }

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
cd "$ROOT"

if [ ! -d engine ] && [ ! -f phb_godcode_vortex.py ]; then
  say "No engine found in $ROOT."
  say "Clone the repo first: git clone https://github.com/jvoidial/phb-godcode-vortex.git"
  exit 1
fi

if [ -n "${TERMUX_VERSION:-}" ] && command -v pkg >/dev/null 2>&1; then
  say "Termux detected; installing python and git"
  pkg update -y >/dev/null 2>&1 || true
  pkg install -y python git >/dev/null 2>&1 || true
fi

if ! command -v python3 >/dev/null 2>&1 && ! command -v python >/dev/null 2>&1; then
  say "python3 is required. Install it with your package manager:"
  say "  macOS:         brew install python"
  say "  Debian/Ubuntu: sudo apt install python3 python3-venv"
  say "  Fedora:        sudo dnf install python3"
  say "  Arch:          sudo pacman -S python"
  say "  Termux:        pkg install python"
  exit 1
fi

mkdir -p gcs gcs/data gcs/output gcs/scripts
[ -f gcs/network_state.json ] || echo "{}" > gcs/network_state.json

for script in run_phb_godcode_vortex.sh gcs/run_phb_p2p.sh scripts/doctor.sh scripts/phb; do
  [ -f "$script" ] && chmod +x "$script" 2>/dev/null || true
done

say "Installation complete."
say "Launch with: ./gcs/run_phb_p2p.sh"
say "Portable CLI: ./scripts/phb help"
