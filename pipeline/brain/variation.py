"""Anti-repetition picker (playbook: YouTube's 'generic or repetitive content' policy).

Each lesson gets one value per axis in config variation.axes (accent colour and music mood since 2026-12-21).
Hook style, layout and pacing are fixed per series by its format (config/series.json, `series_format`), so a
series keeps one recognisable opening and structure; brain/similarity.py checks the substance instead.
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


FIXED = ("hook_style", "layout", "pacing")


def series_format(series: dict, series_id: str | None) -> dict:
    """The format of a pillar in config/series.json, else its default_format, else {}."""
    pil = next((p for p in series.get("pillars", []) if p.get("id") == series_id), None) if series_id else None
    return dict((pil or {}).get("format") or series.get("default_format") or {})


def with_format(combo: dict, fmt: dict, fixed=FIXED) -> dict:
    """A lesson's variation: the series format's fixed axes, then the picked surface axes."""
    return {**{k: fmt[k] for k in fixed if fmt.get(k)}, **combo}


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
