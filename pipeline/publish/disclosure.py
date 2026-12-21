"""When to tick YouTube's AI-use ("altered or synthetic content") box, and what the description says.
Research 2026-12-20, suggestion 8; YouTube help answer 14328491 (read 2026-12-20).

YouTube asks creators to disclose content that seems realistic: a real person appearing to say or do something
they did not, altered footage of a real event or place, a realistic scene that did not happen, and AI music that
is the main focus of the video. Animated, clearly unreal content does not need it; disclosing "alone won't limit
a video's audience or impact its eligibility to earn money". So the box is ticked (yes) when, and only when:

  1. the narrator is a clone of a real person's voice (any narrator other than the generated channel anchor,
     e.g. Joseph's own voice cloned with Drama 3, saying lines he never recorded);
  2. a realistic AI picture or video insert is used (a segment visual with "realistic": true, or a beat of type
     "ai_video" / "insert", e.g. a FramePack or MiniMax H3 shot);
  3. an AI-generated music track is the main focus (the script says "music_focus": true and the music engine
     is a generative model such as ACE Music or ACE-Step).

Otherwise no. Instagram and TikTok keep their AI label on for every video (publishing.flags.ai_label).

Postiz cannot set YouTube's box, so the package says yes/no with the reasons (package.json "ai_use"), READY.md
shows it, and Joseph ticks it in YouTube Studio (docs/channel/youtube-studio-steps.md).

A second, hard rule (YouTube: AI personas presented as human experts on sensitive topics are not monetizable):
a synthetic narrator never gives finance, health, legal or political advice. Every Sinwave narrator is
synthetic (the anchor is generated, Joseph's clone is synthetic speech), so `sensitive()` stops such a topic at
planning time.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

AI_MUSIC = re.compile(r"ace|stable-audio|musicgen|suno|udio|riffusion", re.I)
INSERT_TYPES = {"ai_video", "insert"}

SENSITIVE = {
    "finance": r"invest\w*|stocks?|shares? market|crypto\w*|bitcoin|ethereum|loan|mortgage|retirement|pension|"
               r"compound interest|inflation|tax(es)?|trading|forex|savings account|"
               r"inversi[oó]n\w*|invertir|acciones de bolsa|criptomoneda\w*|pr[eé]stamo|hipoteca|jubilaci[oó]n|"
               r"impuestos?|inflaci[oó]n|inter[eé]s compuesto",
    # not "treatment": acoustic treatment of a room is an audio topic
    "health": r"diagnos\w*|medical treatment|cure|medication|medicine|symptoms?|therapy|doctor|disease|supplements?|"
              r"diagn[oó]stic\w*|tratamiento m[eé]dico|curar|medicamento\w*|s[ií]ntomas?|terapia|m[eé]dico|enfermedad",
    "legal": r"lawsuit|sue|legal advice|lawyer|attorney|contract law|court|is it legal|"
             r"demanda judicial|demandar|abogado|asesor[ií]a legal|es legal",
    "political": r"election|vote|voting|candidate|political party|government policy|"
                 r"elecci[oó]n(es)?|votar|candidat[oa]|partido pol[ií]tico",
}


def sensitive(text: str) -> str | None:
    """The sensitive-advice category a topic falls in (finance, health, legal, political), else None."""
    t = str(text or "").lower()
    for cat, pat in SENSITIVE.items():
        if re.search(rf"\b({pat})\b", t):
            return cat
    return None


def narrator_id(cfg: dict, ldir: Path, lang: str) -> str:
    """The narrator a lesson is voiced with: the Editor's per-video choice (voice.json), else the channel's
    (engines.voice.narrator.<lang>), else "anchor"."""
    try:
        name = json.loads((Path(ldir) / "voice.json").read_text(encoding="utf-8")).get(lang)
    except (OSError, ValueError):
        name = None
    if not name:
        name = ((cfg.get("engines", {}).get("voice", {}).get("narrator") or {}).get(lang)) or "anchor"
    return str(name)


def is_cloned(voice: str) -> bool:
    """Every narrator except the generated channel anchor is a recording of a real person, cloned."""
    return str(voice or "anchor").rpartition("/")[2] != "anchor"


def realistic_inserts(script: dict) -> list[str]:
    """Segment ids whose picture is a realistic AI insert."""
    out = []
    for s in script.get("segments", []):
        v = s.get("visual") or {}
        if isinstance(v, dict) and (v.get("realistic") is True or v.get("type") in INSERT_TYPES):
            out.append(s.get("id"))
    return out


def ai_music_focus(cfg: dict, script: dict) -> bool:
    engine = str(cfg.get("engines", {}).get("music", {}).get("default") or "")
    return bool(script.get("music_focus")) and bool(AI_MUSIC.search(engine))


def decide(cfg: dict, script: dict, voice: str, lang: str) -> dict:
    """{"tick": True/False, "reasons": [...], "line": the description's disclosure line}."""
    reasons = []
    if is_cloned(voice):
        reasons.append(f"the narrator ({voice}) is a clone of a real person's voice saying lines they never recorded")
    ins = realistic_inserts(script)
    if ins:
        reasons.append(f"realistic AI picture or video in {', '.join(ins)}")
    if ai_music_focus(cfg, script):
        reasons.append("an AI-generated music track is the main focus")
    pub = cfg.get("publishing", {})
    lines = pub.get("disclosure_line_cloned") if is_cloned(voice) else pub.get("disclosure_line")
    return {"tick": bool(reasons), "reasons": reasons, "narrator": voice, "line": (lines or {}).get(lang)}
