"""One-tick runtime that produces a complete state page for the mesh.

Reuses the deterministic math/codex layers from the classic engine and adds the
fields the network tracks: geometry, thresholds, quantum control, chronovisor.
"""

from __future__ import annotations

import hashlib
import os
import time

from .core_math import PHI, coherence, resonance, vitruvian_threshold
from .codex import DA_VINCI_CODEX
from .energy import energy_signature
from .main import simulate
from .portal import portal_for_page
from .veil import veil_state
from .voxels import build_voxels_for_sequence


def _seed_int(seed) -> int:
    if seed is None:
        # Mix wall clock with per-process entropy so co-timed nodes diverge.
        seed = int.from_bytes(os.urandom(4), "little") ^ int(time.time() * 1000)
    if isinstance(seed, str):
        seed = int(hashlib.sha256(seed.encode()).hexdigest()[:12], 16)
    return int(seed) % (2 ** 31)


def tick(seed=None, steps: int = 12, attempts_per_step: int = 60) -> dict:
    seed = _seed_int(seed)
    result = simulate(steps=steps, dt=1.0, attempts_per_step=attempts_per_step, seed=seed)
    matches = result.get("matches") or []
    if matches:
        t, c, s, seq = matches[-1]
    else:
        t, c, s, seq = float(steps - 1), 0.9, 0.85, list(DA_VINCI_CODEX)

    r = resonance(t, c)
    veil = veil_state(c, s)
    energy = energy_signature(c, r)
    voxels = build_voxels_for_sequence(seq)

    step = max(1, int(t) // 12 or 1)
    chronovisor = [
        [point, round(coherence(point), 6), round(resonance(point, coherence(point)), 6)]
        for point in range(0, max(2, int(t) + 1), step)
    ]

    return {
        "page_id": hashlib.sha256(f"{seed}:{t}:{''.join(seq)}".encode()).hexdigest()[:16],
        "generated": time.time(),
        "seed": seed,
        "time": t,
        "coherence": round(c, 6),
        "stability": round(s, 6),
        "resonance": round(r, 6),
        "sequence": seq,
        "portal": portal_for_page(c, s),
        "voxels": voxels,
        "veil": veil,
        "energy": energy,
        "temporal_resonance": round(r, 6),
        "voxel_integrity": 100.0,
        "veil_state": veil["phase"],
        "thresholds": {
            "coherence": c >= 0.93,
            "stability": s >= 0.80,
            "vitruvian": vitruvian_threshold(c, s),
        },
        "geometry": {
            "symbols": len(seq),
            "phi": PHI,
            "proportion": round((c / s) if s else 0.0, 6),
            "vertices": len(voxels),
        },
        "quantum_control": {
            "key": int(hashlib.sha256(str(seed).encode()).hexdigest()[:6], 16),
            "locked": not vitruvian_threshold(c, s),
            "pq": False,
        },
        "chronovisor": {"samples": chronovisor},
    }
