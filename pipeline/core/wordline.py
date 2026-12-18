"""Word timeline: when each word of the narration is spoken, in video time, so visuals and sounds can land on it.

    words.json  {"engine": "faster-whisper" | "estimate", "words": [
                  {"segment": "s03", "i": 4, "word": "helium", "start_s": 12.84, "end_s": 13.21, "source": "asr"}]}

source is "asr" (heard by faster-whisper and matched to the script word), "between" (not heard clearly; placed
between the heard words around it) or "estimate" (no faster-whisper: placed by character share of the line).

A cue names its word with "on_word":
    "sfx": {"tag": "pop", "on_word": "helium"}       the sound starts as the word starts
    "visual": {..., "on_word": "helium"}             the scene may start its reveal at that word
check_script() makes sure every on_word is a word of its own line (before voicing); check_built() makes sure
the narrator really said it (after voicing), so a cue never fires on a word that was dropped or changed.
"""

from __future__ import annotations

import difflib
import json
import re
import unicodedata
from pathlib import Path

CUE_DOC = """WORD CUES: a sound effect or a visual can wait for a spoken word of its own line:
  "sfx": {"tag": "pop", "on_word": "helium"}   or   "visual": {..., "on_word": "helium"}
  Use it for the one word the picture or sound is about. The word must appear in that segment's narration."""

_WORD = re.compile(r"[\w'’-]+", re.UNICODE)


def norm(w: str) -> str:
    w = unicodedata.normalize("NFKD", str(w).lower())
    w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^\w]", "", w)


def script_words(text: str) -> list[str]:
    return [m.group(0) for m in _WORD.finditer(str(text))]


def asr_words(wav: Path, lang: str) -> list[tuple[str, float, float]] | None:
    """(word, start, end) heard in one take, seconds from the take's start; None without faster-whisper."""
    try:
        from . import qa
        model = qa.asr_model()
        if model is None:
            return None
        segs, _ = model.transcribe(qa._audio16k(wav), language=lang, beam_size=1, vad_filter=False,
                                   word_timestamps=True)
        return [(w.word.strip(), float(w.start), float(w.end)) for s in segs for w in (s.words or [])] or None
    except Exception:                                                     # noqa: BLE001
        return None


def align(words: list[str], heard: list[tuple[str, float, float]] | None, speech_s: float) -> list[dict]:
    """A time for every script word. Heard words are matched in order (difflib); the rest are placed between."""
    n = len(words)
    if not n:
        return []
    if not heard:
        chars = [max(1, len(w)) for w in words]
        tot, acc, out = sum(chars), 0, []
        for w, c in zip(words, chars):
            a = speech_s * acc / tot
            acc += c
            out.append({"word": w, "start": round(a, 3), "end": round(speech_s * acc / tot, 3), "source": "estimate"})
        return out
    a = [norm(w) for w in words]
    b = [norm(h[0]) for h in heard]
    times: list[tuple[float, float] | None] = [None] * n
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            times[blk.a + k] = heard[blk.b + k][1:]
    out = [{"word": w, "start": round(t[0], 3), "end": round(t[1], 3), "source": "asr"} if t else
           {"word": w, "start": None, "end": None, "source": "between"} for w, t in zip(words, times)]
    i = 0
    while i < n:                                                  # fill gaps between known neighbours
        if out[i]["start"] is not None:
            i += 1
            continue
        j = i
        while j < n and out[j]["start"] is None:
            j += 1
        lo = out[i - 1]["end"] if i > 0 else 0.0
        hi = out[j]["start"] if j < n else max(lo, speech_s)
        span = max(hi - lo, 0.0)
        for k in range(i, j):
            out[k]["start"] = round(lo + span * (k - i) / (j - i), 3)
            out[k]["end"] = round(lo + span * (k - i + 1) / (j - i), 3)
        i = j
    return out


def build(script: dict, timing: dict, heard_by_seg: dict | None) -> dict:
    """Lesson word timeline in video time from timing.json and the words heard in each paced take."""
    lead = float(timing.get("lead_in_s", 0.15))
    by_id = {s["id"]: s for s in script["segments"]}
    rows, any_heard = [], False
    for t in timing["segments"]:
        seg = by_id.get(t["id"])
        if not seg:
            continue
        heard = (heard_by_seg or {}).get(t["id"])
        any_heard = any_heard or bool(heard)
        base = float(t["start_s"]) + lead
        for i, w in enumerate(align(script_words(seg["narration"]), heard, float(t.get("speech_s", 0)))):
            rows.append({"segment": t["id"], "i": i, "word": w["word"], "start_s": round(base + w["start"], 3),
                         "end_s": round(base + w["end"], 3), "source": w["source"]})
    return {"engine": "faster-whisper" if any_heard else "estimate", "words": rows}


def find(timeline: dict, segment: str, word: str, nth: int = 1) -> dict | None:
    """The nth time `word` is said in `segment` (accents and case ignored; a word may be several, e.g. "low pass")."""
    target = [norm(x) for x in script_words(word)]
    ws = [w for w in timeline.get("words", []) if w["segment"] == segment]
    seen = 0
    for k in range(len(ws) - len(target) + 1):
        if [norm(w["word"]) for w in ws[k:k + len(target)]] == target:
            seen += 1
            if seen == nth:
                hit = dict(ws[k])
                hit["end_s"] = ws[k + len(target) - 1]["end_s"]
                hit["sources"] = sorted({w["source"] for w in ws[k:k + len(target)]})
                return hit
    return None


def cues(script: dict) -> list[dict]:
    """Every on_word in the script: in sound-effect cues and in visual beats."""
    out = []
    for s in script.get("segments", []):
        sfx = s.get("sfx")
        for c in (sfx if isinstance(sfx, list) else [sfx] if sfx else []):
            if isinstance(c, dict) and c.get("on_word"):
                out.append({"segment": s["id"], "kind": "sfx", "tag": c.get("tag"), "word": c["on_word"],
                            "nth": int(c.get("nth", 1))})
        v = s.get("visual") or {}
        if isinstance(v, dict) and v.get("on_word"):
            out.append({"segment": s["id"], "kind": "visual", "tag": v.get("type"), "word": v["on_word"],
                        "nth": int(v.get("nth", 1))})
    return out


def check_script(script: dict) -> list[str]:
    """Before voicing: each on_word must be in its own segment's narration (the nth time, if nth is set)."""
    errs = []
    by_id = {s["id"]: s for s in script.get("segments", [])}
    for c in cues(script):
        words = script_words(by_id[c["segment"]].get("narration", ""))
        fake = {"words": [{"segment": c["segment"], "word": w, "start_s": 0, "end_s": 0, "source": "estimate"}
                          for w in words]}
        if not find(fake, c["segment"], c["word"], c["nth"]):
            errs.append(f"{c['segment']}: {c['kind']} cue on_word '{c['word']}' is not in this line's narration"
                        + (f" {c['nth']} times" if c["nth"] > 1 else ""))
    return errs


def check_built(script: dict, timeline: dict) -> tuple[list[str], list[dict]]:
    """After voicing: each cue's word must have been heard. Returns (errors, cue times)."""
    errs, placed = [], []
    for c in cues(script):
        hit = find(timeline, c["segment"], c["word"], c["nth"])
        if not hit:
            errs.append(f"{c['segment']}: on_word '{c['word']}' not found")
            continue
        placed.append({**c, "at_s": hit["start_s"], "sources": hit["sources"]})
        if timeline.get("engine") == "faster-whisper" and "asr" not in hit["sources"] and hit["sources"] != ["estimate"]:
            errs.append(f"{c['segment']}: the narrator did not clearly say '{c['word']}' (cue at {hit['start_s']:.2f} s "
                        f"is a guess); re-voice the line or move the cue")
    return errs, placed


def ensure(build_dir: Path, script: dict, timing: dict, wavs: dict, lang: str, use_asr: bool = True) -> dict:
    """words.json in the build folder, remade when the takes or the timing changed."""
    out = Path(build_dir) / "words.json"
    key = {sid: [str(w), Path(w).stat().st_mtime] for sid, w in wavs.items() if Path(w).exists()}
    key["_timing"] = [t["start_s"] for t in timing["segments"]]
    key["_asr"] = use_asr
    if out.exists():
        old = json.loads(out.read_text(encoding="utf-8"))
        if old.get("key") == json.loads(json.dumps(key)):
            return old
    heard = {sid: asr_words(Path(w), lang) for sid, w in wavs.items() if Path(w).exists()} if use_asr else {}
    tl = build(script, timing, heard)
    tl["key"] = key
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(tl, indent=1, ensure_ascii=False), encoding="utf-8")
    return tl
