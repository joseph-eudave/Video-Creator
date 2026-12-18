"""Caption files (SRT and WebVTT) with short, readable cues.

Each narration line is split into cues of at most two lines of `max_chars` characters, broken at sentence and
comma boundaries where possible. Cue times come from word timings when we have them (faster-whisper on the
narrator's takes, `words_for()`), else from the share of characters, which is close for steady narration.
Pure functions apart from `words_for`, so they are tested without audio.
"""

from __future__ import annotations

import re
from pathlib import Path

BREAK_AFTER = re.compile(r"[.?!…;:,]$")
SENTENCE_END = re.compile(r"[.?!…][\"'”»)]?$")


def _chunks(words: list[str], max_chars: int, max_lines: int) -> list[list[list[int]]]:
    """Cues as lines of word indexes: lines filled up to max_chars, at most max_lines per cue. A sentence end
    closes the cue; a comma closes a line that is already more than half full."""
    cues, lines, line, size = [], [], [], 0

    def close_line():
        nonlocal line, size
        if line:
            lines.append(line)
        line, size = [], 0

    def close_cue():
        nonlocal lines
        close_line()
        if lines:
            cues.append(lines)
        lines = []
    for i, w in enumerate(words):
        add = len(w) + (1 if line else 0)
        if line and size + add > max_chars:
            close_line()
            if len(lines) >= max_lines:
                close_cue()
            add = len(w)
        line.append(i)
        size += add
        if SENTENCE_END.search(w):
            close_cue()
        elif BREAK_AFTER.search(w) and size > max_chars // 2:
            close_line()
            if len(lines) >= max_lines:
                close_cue()
    close_cue()
    return cues


def _no_lone_cue(groups: list[list[list[int]]], words: list[str]) -> list[list[list[int]]]:
    """A cue of one word flashes past; give it the last word of the cue before (when that cue keeps at least
    two words and the two words belong to the same sentence)."""
    for n in range(1, len(groups)):
        g, prev = groups[n], groups[n - 1]
        if sum(map(len, g)) != 1 or sum(map(len, prev)) < 3:
            continue
        k = prev[-1][-1]
        if SENTENCE_END.search(words[k]):
            continue
        prev[-1] = prev[-1][:-1]
        if not prev[-1]:
            prev.pop()
        g[0] = [k, *g[0]]
    return groups


def _layout(idxs: list[int], words: list[str], max_chars: int) -> list[list[int]]:
    """Word indexes filled into lines of at most max_chars."""
    lines, line, size = [], [], 0
    for k in idxs:
        add = len(words[k]) + (1 if line else 0)
        if line and size + add > max_chars:
            lines.append(line)
            line, size, add = [], 0, len(words[k])
        line.append(k)
        size += add
    return lines + ([line] if line else [])


def _hold_last(groups, words, at, until: float, max_chars: int, max_lines: int, min_s: float):
    """The last cue of a line may stay up past the line's end, until the next line starts. When even that
    is shorter than min_s, it takes words from the end of the cue before (same sentence only, keeping that
    cue readable), so it starts earlier instead of flashing past."""
    while len(groups) > 1:
        last, prev = groups[-1], groups[-2]
        if until - at(last[0][0]) >= min_s:
            return groups
        flat_prev = [k for ln in prev for k in ln]
        k = flat_prev[-1]
        moved = _layout([k] + [j for ln in last for j in ln], words, max_chars)
        if (len(flat_prev) < 3 or SENTENCE_END.search(words[k]) or len(moved) > max_lines
                or at(k) - at(flat_prev[0]) < min_s):
            return groups
        groups = groups[:-2] + [_layout(flat_prev[:-1], words, max_chars), moved]
    return groups


def cues(segments: list[dict], max_chars: int = 42, max_lines: int = 2, min_s: float = 0.8,
         word_times: bool = False) -> list[dict]:
    """segments: [{"start": s, "end": s, "text": narration, "words": [(start, end), ...] or None}] in seconds
    of the final video. Returns [{"start", "end", "text"}] in order, never overlapping. The last cue of a
    line may run into the pause after it, so a short last phrase is still on screen for min_s.
    word_times: each cue also gets "words", the start of each of its words (for word-by-word captions)."""
    out = []
    for si, seg in enumerate(segments):
        words = seg["text"].split()
        if not words:
            continue
        t0, t1 = float(seg["start"]), float(seg["end"])
        until = max(t1, float(segments[si + 1]["start"])) if si + 1 < len(segments) else t1 + min_s
        heard = seg.get("words") or []
        chars = [len(w) + 1 for w in words]
        total = sum(chars)

        def at(i: int) -> float:                     # time at which script word i starts
            if heard:
                k = min(len(heard) - 1, int(i * len(heard) / len(words)))
                return min(t1, max(t0, float(heard[k][0])))
            return t0 + (t1 - t0) * sum(chars[:i]) / total
        groups = _no_lone_cue(_chunks(words, max_chars, max_lines), words)
        groups = _hold_last(groups, words, at, until, max_chars, max_lines, min_s)
        for n, g in enumerate(groups):
            start = at(g[0][0])
            last = n + 1 == len(groups)
            end = t1 if last else at(groups[n + 1][0][0])
            if len(g) == 2 and len(g[1]) == 1 and len(g[0]) > 2:     # no lone word on the second line
                g = [g[0][:-1], [g[0][-1], *g[1]]]
            text = "\n".join(" ".join(words[k] for k in ln) for ln in g)
            cap = until if last else t1
            cue = {"start": start, "end": min(cap, max(end, start + min_s)), "text": text}
            if word_times:
                cue["words"] = [max(start, at(k)) for ln in g for k in ln]
            out.append(cue)
    for a, b in zip(out, out[1:]):                   # a long minimum must not run into the next cue
        a["end"] = min(a["end"], b["start"])
    return out


def scene_cues(timing: dict | None, script: dict, max_chars: int = 26, max_lines: int = 1,
               words: dict | None = None, with_words: bool = False) -> dict[str, list]:
    """Burned-in captions for the lesson scene: per segment id, [(seconds after the segment starts, text)].
    Same splitter as the caption files, with shorter cues (a few words) because they sit on the picture.
    Timed by the narrator's words when `words` has them (segment id -> [(start, end)] inside the take,
    from words_for), else by the share of characters over the take.
    with_words: each entry is (at, text, [start of each word, seconds after the segment starts]) so the
    scene can light up the word being said (captions.burned.style "words")."""
    by_id = {s["id"]: s for s in script.get("segments", [])}
    if timing:
        lead = timing.get("lead_in_s", 0.15)
        slots = [(t["id"], t["start_s"], t["fit_s"], t["speech_s"]) for t in timing["segments"]]
    else:                                           # rendered by hand: the script's own durations
        lead, at, slots = 0.0, 0.0, []
        for sg in script.get("segments", []):
            d = float(sg.get("fit_s", sg.get("duration_s", 3)))
            slots.append((sg["id"], at, d, d))
            at += d
    segs = []
    for sid, st, _, speech in slots:
        if sid not in by_id:
            continue
        w = (words or {}).get(sid) if timing else None
        segs.append({"start": st + lead, "end": st + lead + speech + 0.1,
                     "text": str(by_id[sid].get("narration", "")).strip(),
                     "words": [(st + lead + a, st + lead + b) for a, b in w] if w else None})
    out: dict[str, list] = {sid: [] for sid, *_ in slots}
    for c in cues(segs, max_chars, max_lines, word_times=with_words):
        for sid, st, fit, _ in slots:
            if st <= c["start"] < st + fit:
                at = max(0.0, c["start"] - st)
                out[sid].append((at, c["text"], [round(max(0.0, x - st), 3) for x in c["words"]]) if with_words
                                else (at, c["text"]))
                break
    for sid in out:                                 # the first cue shows from the segment's first frame
        if out[sid]:
            out[sid][0] = (0.0, *out[sid][0][1:])
    return out


def glyph_spans(lines: list[str]) -> list[tuple[int, int, int]]:
    """Where each word sits in a caption drawn as one Text per line: (line, first glyph, end glyph).
    Manim's Text has one glyph per character that is not a space (ligatures are off), so the word-by-word
    highlight colours glyphs without re-laying out the line."""
    out = []
    for li, line in enumerate(lines):
        g = 0
        for w in line.split():
            out.append((li, g, g + len(w)))
            g += len(w)
    return out


def active_word(starts: list[float], t: float) -> int:
    """Index of the word being said at t (seconds after the segment starts), -1 before the first."""
    k = -1
    for i, s in enumerate(starts):
        if s <= t + 1e-6:
            k = i
    return k


def _ts(t: float, sep: str) -> str:
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}{sep}{ms % 1000:03d}"


def srt(cs: list[dict]) -> str:
    return "\n".join(f"{i}\n{_ts(c['start'], ',')} --> {_ts(c['end'], ',')}\n{c['text']}\n" for i, c in enumerate(cs, 1))


def vtt(cs: list[dict]) -> str:
    return "WEBVTT\n\n" + "\n".join(f"{_ts(c['start'], '.')} --> {_ts(c['end'], '.')}\n{c['text']}\n" for c in cs)


def words_for(wav: Path, lang: str) -> list[tuple[float, float]] | None:
    """Start and end of each word the narrator says in one take (seconds from the take's start), or None when
    faster-whisper is not installed or fails. Uses the QA model, so it is loaded once per build."""
    try:
        from . import qa
        model = qa.asr_model()
        if model is None:
            return None
        segs, _ = model.transcribe(qa._audio16k(wav), language=lang, beam_size=1, vad_filter=False,
                                   word_timestamps=True)
        return [(w.start, w.end) for s in segs for w in (s.words or [])] or None
    except Exception:                                                     # noqa: BLE001 - fall back to char share
        return None
