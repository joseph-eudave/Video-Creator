"""Search demand from YouTube search suggestions (the autocomplete box), cached on disk.

No key, no account. Suggestions are what people actually type, ranked by how often; a question that
appears high, for several seed phrasings, has real demand. Offline or blocked: every call returns []
and the backlog falls back to a flat demand score, so planning never stops on research.
"""

from __future__ import annotations

import hashlib
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

from core import config

CACHE = config.ROOT / "data" / "research" / "suggest"
URL = "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&hl={hl}&q={q}"


def suggestions(query: str, hl: str = "en", cache_days: float = 7, timeout: float = 8.0) -> list[str]:
    key = hashlib.sha1(f"{hl}|{query.lower().strip()}".encode()).hexdigest()[:16]
    f = CACHE / f"{key}.json"
    if f.exists() and time.time() - f.stat().st_mtime < cache_days * 86400:
        return json.loads(f.read_text(encoding="utf-8"))["s"]
    try:
        req = urllib.request.Request(URL.format(hl=urllib.parse.quote(hl), q=urllib.parse.quote(query)),
                                     headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
        data = json.loads(raw)
        out = [s for s in data[1] if isinstance(s, str)] if isinstance(data, list) and len(data) > 1 else []
    except Exception:                       # offline, blocked, changed format: no demand signal
        return []
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"q": query, "hl": hl, "s": out, "at": time.time()}, ensure_ascii=False), encoding="utf-8")
    return out


def expand(seed: str, hl: str = "en", cache_days: float = 7) -> list[dict]:
    """The seed plus what people type around it: [{'q', 'rank', 'demand'}], demand in 0..1."""
    rows: dict[str, dict] = {}
    for probe in (seed, seed + " ", "how " + seed if not seed.startswith(("how", "what", "why", "que", "como", "por"))
                  else seed + " explained"):
        for i, s in enumerate(suggestions(probe.strip(), hl, cache_days)):
            k = " ".join(s.lower().split())
            r = rows.setdefault(k, {"q": s, "rank": i, "hits": 0})
            r["rank"] = min(r["rank"], i)
            r["hits"] += 1
    for r in rows.values():                 # top of the list and seen from several probes = in demand
        r["demand"] = round(min(1.0, (1.0 - r["rank"] / 10) * (0.6 + 0.2 * r["hits"])), 3)
    return sorted(rows.values(), key=lambda r: -r["demand"])
