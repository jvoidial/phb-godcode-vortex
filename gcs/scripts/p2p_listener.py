#!/usr/bin/env python3
"""Minimal TCP listener that stores incoming PHB evolution packets."""

from __future__ import annotations

import json
import os
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "gcs" / "network_state.json"

HOST = "127.0.0.1"
PORT = int(os.environ.get("PHB_LISTEN_PORT", "5050"))

print("[GCS LISTENER] Starting listener...")

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

try:
    s.bind((HOST, PORT))
except OSError as exc:
    print(f"[GCS LISTENER] ERROR: {exc}")
    sys.exit(1)

s.listen(5)
print(f"[GCS LISTENER] Listening on {HOST}:{PORT}")

while True:
    conn, addr = s.accept()
    data = conn.recv(65535).decode("utf-8").strip()

    if not data:
        conn.close()
        continue

    try:
        parsed = json.loads(data)
    except json.JSONDecodeError:
        print(f"[GCS LISTENER] TEXT received from {addr[0]}: {data}")
        conn.sendall(b"[GCS LISTENER] OK: TEXT received\n")
        conn.close()
        continue

    print(f"[GCS LISTENER] JSON received from {addr[0]} (PHB evolution packet)")
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(parsed, indent=2), encoding="utf-8")
    conn.sendall(b"[GCS LISTENER] OK: JSON stored\n")
    conn.close()
