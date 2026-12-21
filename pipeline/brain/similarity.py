"""Does a new lesson say the same thing as one already published? (research 2026-12-20, suggestion 4)

YouTube's policy allows a recognisable series format (same opening move, same structure) as long as every video
has a distinct storyline, focus or concept; it does not pay for "similar or repetitive content". So each lesson's
one-sentence summary (plan field "summary", else its objective, else its title) is compared with the last
`window` published lessons (default 20) and with the lessons planned before it in the same plan. A lesson that
reads like one of them gets a warning in the plan log and `similar_to` in plan.json: change the substance, not
the title.

History: data/published-summaries.json, one entry per lesson the first time `vc publish` schedules it (kept when
topics/ is cleaned up). The comparison is plain word overlap (cosine over content words, English and Spanish
stop words removed, plural/verb endings trimmed): no model, no network, and good enough to catch "the same
sentence with other words around it". A summary that shares most of its content words with another scores
about 0.6 or more.
"""

from __future__ import annotations

import json
import math
import re
import time
from collections import Counter
from pathlib import Path

THRESHOLD = 0.6
WINDOW = 20
WORD = re.compile(r"[a-záéíóúüñ0-9]+", re.I)
STOP = set("""a an the and or but of to in on at for with by from as is are was were be been being it its this that
these those what which who how why when where do does did can could will would should you your we our they their he she
his her them than then so if not no yes into out up down over under about more most less very just also only one two
el la los las un una unos unas y o pero de del al en con por para como es son era fue ser que qué cuando donde cómo
por qué se su sus lo le les tu tus te mi mis nos más menos muy también solo este esta estos estas ese esa eso no sí
lesson video shows learn learns viewer viewers explains explain""".split())


def stem(w: str) -> str:
    w = w.lower()
    for suf in ("ing", "es", "s", "ed"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def terms(text: str) -> Counter:
    return Counter(stem(w) for w in WORD.findall(str(text or "")) if w.lower() not in STOP and len(w) > 1)


def score(a: str, b: str) -> float:
    """Cosine similarity of the content words of two summaries, 0..1."""
    ta, tb = terms(a), terms(b)
    if not ta or not tb:
        return 0.0
    dot = sum(ta[k] * tb[k] for k in ta.keys() & tb.keys())
    return dot / (math.sqrt(sum(v * v for v in ta.values())) * math.sqrt(sum(v * v for v in tb.values())))


def summary_of(lesson: dict) -> str:
    return str(lesson.get("summary") or lesson.get("objective") or lesson.get("title") or "").strip()


def history_path(root: Path) -> Path:
    return Path(root) / "data" / "published-summaries.json"


def load(root: Path) -> list[dict]:
    try:
        data = json.loads(history_path(root).read_text(encoding="utf-8"))
        return [e for e in data if isinstance(e, dict) and e.get("summary")]
    except (OSError, ValueError):
        return []


def record_published(root: Path, topic: str, lesson: str, summary: str) -> bool:
    """Add a lesson the first time it is published. Returns False when it was already there or has no summary."""
    summary = str(summary or "").strip()
    if not summary:
        return False
    hist = load(root)
    if any(e.get("topic") == topic and e.get("lesson") == lesson for e in hist):
        return False
    hist.append({"topic": topic, "lesson": lesson, "summary": summary, "at": time.strftime("%Y-%m-%dT%H:%M:%S")})
    p = history_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(hist[-500:], indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return True


def check(summary: str, others: list[dict], threshold: float = THRESHOLD) -> list[dict]:
    """The entries of `others` ({topic?, lesson, summary}) that read like `summary`, most similar first."""
    hits = []
    for o in others:
        s = score(summary, o.get("summary", ""))
        if s >= threshold:
            hits.append({"topic": o.get("topic"), "lesson": o.get("lesson"), "summary": o.get("summary"),
                         "score": round(s, 2)})
    return sorted(hits, key=lambda h: -h["score"])


def check_plan(lessons: list[dict], published: list[dict], window: int = WINDOW,
               threshold: float = THRESHOLD) -> dict[int, list[dict]]:
    """{index in lessons: similar entries} against the last `window` published lessons and the lessons before it
    in the same plan."""
    recent = published[-window:]
    out = {}
    for i, l in enumerate(lessons):
        s = summary_of(l)
        if not s:
            continue
        earlier = [{"topic": "this plan", "lesson": x.get("id") or x.get("title"), "summary": summary_of(x)}
                   for x in lessons[:i]]
        hits = check(s, recent + earlier, threshold)
        if hits:
            out[i] = hits
    return out
