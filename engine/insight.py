"""Pluggable 'Prophetic Insight' generator.

Preference order: a local llama.cpp model, an Ollama endpoint, an
OpenAI-compatible endpoint (Groq or the VOIDAI Worker), then a deterministic
template so the network keeps producing insight offline.
"""

from __future__ import annotations

import json
import os
import urllib.request
from urllib.parse import urlparse

_LLM = None


def _require_http_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("LLM URL must be an absolute http(s) URL")
    return url


_TIMEOUT = float(os.environ.get("PHB_LLM_TIMEOUT", "20"))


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
        url = _require_http_url(url.rstrip("/"))
        data = json.dumps({
            "model": os.environ.get("PHB_OLLAMA_MODEL", "llama3.2"),
            "prompt": prompt,
            "stream": False,
        }).encode()
        req = urllib.request.Request(
            url + "/api/generate",
            data=data,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:  # nosec B310 - URL validated above
            return json.loads(resp.read().decode()).get("response", "").strip() or None
    except Exception:
        return None


def _openai_compatible(prompt: str):
    base = os.environ.get("PHB_LLM_BASE_URL", "").rstrip("/")
    key = (
        os.environ.get("PHB_LLM_API_KEY")
        or os.environ.get("GROQ_API_KEY")
        or os.environ.get("OPENAI_API_KEY")
    )
    if base and key:
        try:
            base = _require_http_url(base)
            data = json.dumps({
                "model": os.environ.get("PHB_REMOTE_MODEL", "openai/gpt-oss-20b"),
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": int(os.environ.get("PHB_REMOTE_MAX_TOKENS", "512")),
                "temperature": 0.7,
            }).encode()
            req = urllib.request.Request(
                base + "/chat/completions",
                data=data,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {key}",
                    "User-Agent": "PHB-Vortex/1.0",
                },
            )
            with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:  # nosec B310 - URL validated above
                body = json.loads(resp.read().decode())
            return body["choices"][0]["message"]["content"].strip() or None
        except Exception:
            pass

    worker = os.environ.get("VOIDAI_WORKER_URL", "").rstrip("/")
    wkey = os.environ.get("VOIDAI_WORKER_KEY")
    if worker and wkey:
        try:
            worker = _require_http_url(worker)
            data = json.dumps({
                "messages": [{"role": "user", "content": prompt}],
                "mode": "fast",
                "max_tokens": int(os.environ.get("PHB_REMOTE_MAX_TOKENS", "512")),
            }).encode()
            req = urllib.request.Request(
                worker + "/",
                data=data,
                headers={
                    "Content-Type": "application/json",
                    "X-VOID-KEY": wkey,
                    "User-Agent": "PHB-Vortex/1.0",
                },
            )
            with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:  # nosec B310 - URL validated above
                body = json.loads(resp.read().decode())
            choices = body.get("choices") or []
            if choices:
                return (choices[0].get("message") or {}).get("content", "").strip() or None
            return (body.get("reply") or body.get("content") or "").strip() or None
        except Exception:
            pass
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
    return _llama(prompt) or _ollama(prompt) or _openai_compatible(prompt) or _template(page, gstate)
