"""Engine worker: produce signed-ready pages continuously and publish to disk.

The mesh process reads ~/.phb/state/latest_page.json and broadcasts new pages.
Keeping generation in its own process isolates CPU-heavy work from the network
loop and lets PM2 restart either independently.
"""

from __future__ import annotations

import json
import os
import signal
import time

from phbnet import config

from .insight import get_insight
from .runtime import tick


def _global_state() -> dict:
    try:
        with open(config.path("state", "network_state.json"), "r", encoding="utf-8") as fh:
            return json.load(fh).get("global", {})
    except Exception:
        return {}


def main():
    config.ensure()
    interval = float(os.environ.get("PHB_ENGINE_INTERVAL", "15"))
    out = config.path("state", "latest_page.json")
    log = config.path("logs", "engine.log")
    stop = {"flag": False}

    def _stop(*_):
        stop["flag"] = True

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    print(f"[engine] tick every {interval}s -> {out}", flush=True)
    while not stop["flag"]:
        try:
            page = tick()
            page["insight"] = get_insight(page, _global_state())
            tmp = out + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(page, fh)
            os.replace(tmp, out)
            with open(log, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({
                    "ts": time.time(),
                    "page_id": page["page_id"],
                    "coherence": page["coherence"],
                    "stability": page["stability"],
                }) + "\n")
            print(f"[engine] page {page['page_id']} coherence={page['coherence']}", flush=True)
        except Exception as exc:
            print(f"[engine] error: {exc}", flush=True)

        slept = 0.0
        while slept < interval and not stop["flag"]:
            time.sleep(min(1.0, interval - slept))
            slept += 1.0


if __name__ == "__main__":
    main()
