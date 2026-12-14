#!/usr/bin/env bash
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/.." && pwd)"
echo "[ImmortalStart] Activating immortality protocols..."
mkdir -p "$ROOT/gcs/logs"
date +"%Y-%m-%d %H:%M:%S" >> "$ROOT/gcs/logs/immortality_activation.log"
