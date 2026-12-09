"""Topic backlog: series seeds (config/series.json) expanded with search demand and scored.

    vc backlog                 top 20 candidates, written to data/backlog.json
    vc backlog --pillar waves  one pillar         --refresh  ignore the suggestion cache
    vc new --next              plan the best candidate not done yet (topic.json keeps pillar + search question)

score = demand x pillar weight x freshness. Only questions that keep the seed's words are kept
(suggestions drift: "what is a sine wave" also suggests song titles).
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from core import config
from . import research

OFF_TOPIC = {"inverter", "inverters", "generator", "generators", "ups", "battery", "solar", "lyrics", "song", "meme",
             "minecraft", "roblox", "fortnite", "stock", "crypto", "excel", "calculator"}   # suggestion drift
STOP = {"what", "is", "a", "an", "the", "does", "do", "how", "why", "to", "in", "of", "on", "and", "explained",
        "que", "es", "una", "un", "el", "la", "los", "las", "como", "por", "de", "en", "y", "hace", "son"}


def load_series() -> dict:
    f = config.ROOT / "config" / "series.json"
    return json.loads(f.read_text(encoding="utf-8-sig")) if f.exists() else {"pillars": []}


def _key_words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9áéíóúñ]+", text.lower()) if w not in STOP and len(w) > 1}


def _done() -> dict[str, dict]:
    out = {}
    for t in (config.ROOT / "topics").glob("*/topic.json"):
        try:
            d = json.loads(t.read_text(encoding="utf-8-sig"))
        except ValueError:
            continue
        out[t.parent.name] = {"words": _key_words(d.get("topic", "") + " " + (d.get("search_question") or "")),
                              "pillar": d.get("series"), "mtime": t.stat().st_mtime}
    return out


def build(pillar: str | None = None, refresh: bool = False, limit: int = 20, log=print) -> list[dict]:
    from .writer import slugify
    series = load_series()
    sc = series.get("scoring", {})
    hl = sc.get("suggest_hl", {"en": "en", "es": "es-419"})
    cache_days = 0 if refresh else float(sc.get("cache_days", 7))
    offline = float(sc.get("offline_demand", 0.2))
    done = _done()
    try:                                       # M9: series that perform get a little more room (0.7-1.3)
        from core import analytics
        perf = analytics.weights().get("pillars", {})
    except Exception:                          # noqa: BLE001
        perf = {}
    cands: dict[str, dict] = {}
    online = False
    for p in series.get("pillars", []):
        if pillar and p["id"] != pillar or float(p.get("weight", 1)) <= 0:
            continue
        for pos, seed in enumerate(p.get("seeds", {}).get("en", [])):          # planning is in EN; ES demand checked below
            need = _key_words(seed)
            rows = research.expand(seed, hl.get("en", "en"), cache_days)
            online = online or bool(rows)
            rows = [r for r in rows if len(need & _key_words(r["q"])) >= max(1, len(need) - 1)
                    and not (_key_words(r["q"]) & OFF_TOPIC)] or \
                   [{"q": seed, "rank": 0, "hits": 0, "demand": offline}]
            for r in rows[:4]:
                k = " ".join(sorted(_key_words(r["q"])))
                c = cands.get(k)
                if not c or r["demand"] > c["demand"]:
                    cands[k] = {"question": r["q"], "pillar": p["id"], "pillar_name": p["name"], "seed": seed,
                                "demand": r["demand"], "weight": float(p.get("weight", 1)) * float(perf.get(p["id"], 1.0)),
                                "pos": pos}
    month = time.time() - 30 * 86400
    for c in cands.values():
        w = _key_words(c["question"])
        slug = slugify(c["question"])
        fresh = 1.0
        for name, d in done.items():
            overlap = len(w & d["words"]) / max(1, len(w))
            if name == slug or overlap >= 0.8:
                fresh = 0.0
                break
            if d["pillar"] == c["pillar"] and d["mtime"] > month and overlap >= 0.5:
                fresh = min(fresh, 0.5)
        c["freshness"] = fresh
        c["score"] = round(c["demand"] * c["weight"] * fresh, 3)
    rows = sorted((c for c in cands.values() if c["score"] > 0), key=lambda c: (-c["score"], c["pos"], -c["weight"]))[:limit]   # ties: spread across pillars
    out = {"built_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "online": online, "candidates": rows}
    f = config.ROOT / "data" / "backlog.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    if not online:
        log("backlog: no search suggestions (offline?): scored by pillar weight only")
    return rows


def next_topic(log=print) -> dict | None:
    rows = build(log=log)
    return rows[0] if rows else None
