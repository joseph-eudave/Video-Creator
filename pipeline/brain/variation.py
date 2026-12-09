"""Anti-repetition picker (playbook: YouTube's 'generic or repetitive content' policy).

Each lesson gets one value per axis (hook style, layout, accent, pacing, music mood).
A combination never repeats one of the last `history_window` uploads, and consecutive
lessons differ on at least two axes. History lives in data/variation-history.json.
"""

from __future__ import annotations

import json
import random
from pathlib import Path


def _load(path: Path) -> list[dict]:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
    return []


def pick(cfg: dict, history_path: Path, n: int, seed: int | None = None, save: bool = True) -> list[dict]:
    var = cfg.get("variation", {})
    axes: dict = var.get("axes", {})
    window = int(var.get("history_window", 20))
    rng = random.Random(seed)
    history = _load(history_path)
    try:                                       # M9: values that performed better are picked a little more often
        perf = json.loads((history_path.parent / "analytics-weights.json").read_text(encoding="utf-8")).get("axes", {})
    except (OSError, ValueError):
        perf = {}

    def choose(k, vals):
        w = [max(0.3, float(perf.get(k, {}).get(str(v), 1.0))) for v in vals]
        return rng.choices(vals, weights=w)[0]
    out = []
    for _ in range(n):
        recent = history[-window:]
        best, best_score = None, -1
        for _try in range(200):
            combo = {k: choose(k, v) for k, v in axes.items()}
            if combo in recent:
                continue
            last = history[-1] if history else {}
            diff = sum(combo.get(k) != last.get(k) for k in axes)
            # prefer values used least recently
            score = diff * 10 - sum(1 for h in recent[-5:] for k in axes if h.get(k) == combo[k])
            if diff >= 2 and score > best_score:
                best, best_score = combo, score
        best = best or {k: rng.choice(v) for k, v in axes.items()}
        out.append(best)
        history.append(best)
    if save:
        history_path.parent.mkdir(parents=True, exist_ok=True)
        history_path.write_text(json.dumps(history[-200:], indent=1), encoding="utf-8")
    return out
