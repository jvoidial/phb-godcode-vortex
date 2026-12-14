#!/usr/bin/env python3
"""Portable PHB launcher for Termux, Linux, macOS, and Windows."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PYTHON = os.environ.get("PHB_PYTHON") or sys.executable

USAGE = """phb <command> [args]

Commands:
  engine            one-shot symbolic report (python -m engine)
  loop              continuous engine pages -> ~/.phb/state/latest_page.json
  node              signed mesh node (python -m phbnet)
  client ...        mesh client (health, peers, state, watch, push, doctor)
  symbolic ...      symbolic protocol commands (describe, vortex, classify)
  doctor            check mesh, API, and tunnel
  setup             install dependencies and link the four repos
  test              run the test suite
"""

MODULES = {
    "engine": ["-m", "engine"],
    "loop": ["-m", "engine.loop"],
    "node": ["-m", "phbnet"],
    "client": ["-m", "phbclient"],
    "symbolic": ["-m", "phb_symbolic"],
}


def _env() -> dict:
    env = dict(os.environ)
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = ROOT + (os.pathsep + existing if existing else "")
    env.setdefault("PYTHONUTF8", "1")
    return env


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("help", "-h", "--help"):
        print(USAGE, end="")
        return 0

    command, rest = argv[0], argv[1:]
    env = _env()

    if command in MODULES:
        return subprocess.call([PYTHON, *MODULES[command], *rest], cwd=ROOT, env=env)
    if command == "test":
        return subprocess.call(
            [PYTHON, "-m", "unittest", "discover", "-s", os.path.join(ROOT, "tests"), *rest],
            cwd=ROOT,
            env=env,
        )
    if command in ("doctor", "setup"):
        bash = shutil.which("bash")
        if not bash:
            print(f"{command} needs bash (use Git Bash on Windows).", file=sys.stderr)
            return 1
        script = os.path.join(ROOT, "scripts", "doctor.sh" if command == "doctor" else "setup_phb.sh")
        return subprocess.call([bash, script, *rest], cwd=ROOT, env=env)

    print("unknown command: %s\n" % command, file=sys.stderr)
    print(USAGE, end="", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
