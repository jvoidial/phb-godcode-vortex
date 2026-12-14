"""Pluggable 'Prophetic Insight' generator.

Preference order: a local llama.cpp model, then an Ollama endpoint, then a
deterministic template so the network keeps producing insight offline.
"""

from __future__ import annotations

import json
import os
import urllib.request

_LLM = None


def _prompt(page: dict, gstate: dict) -> str:
    seq = " ".join(page.get("sequence", []))
    return (
        "You are the PHB Vortex oracle. "
        f"Network coherence {gstate.get('coherence', 0):.3f} across "
        f"{gstate.get('nodes', 0)} node(s). Codex sequence: {seq}. "
        "Write one sentence of prophetic insight about the emerging geometry."
    )


def _llama(prompt: str):
    global _LLM
    model = os.environ.get("PHB_LLM_MODEL")
    if not model or not os.path.exists(model):
        return None
    try:
        if _LLM is None:
            from llama_cpp import Llama

            _LLM = Llama(model_path=model, n_ctx=512, n_threads=2, verbose=False)
        out = _LLM(prompt, max_tokens=64, temperature=0.7)
        return out["choices"][0]["text"].strip() or None
    except Exception:
        return None


def _ollama(prompt: str):
    url = os.environ.get("PHB_OLLAMA_URL")
    if not url:
        return None
    try:
        data = json.dumps({
            "model": os.environ.get("PHB_OLLAMA_MODEL", "llama3.2"),
            "prompt": prompt,
            "stream": False,
        }).encode()
        req = urllib.request.Request(
            url.rstrip("/") + "/api/generate",
            data=data,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode()).get("response", "").strip() or None
    except Exception:
        return None


def _template(page: dict, gstate: dict) -> str:
    band = (page.get("energy") or {}).get("band", "MID")
    phase = (page.get("veil") or {}).get("phase", "THIN")
    return (
        f"The {band.lower()} energy band meets a {phase.lower()} veil at coherence "
        f"{page.get('coherence', 0):.3f}; {gstate.get('nodes', 0)} node(s) hold the field."
    )


def get_insight(page: dict, global_state: dict | None = None) -> str:
    gstate = global_state or {}
    prompt = _prompt(page, gstate)
    return _llama(prompt) or _ollama(prompt) or _template(page, gstate)
