"""Video editor: change a finished video without remaking all of it.

Rules (the owner's picks, 2026-12):
  - Voice: a new narrator applies to the whole video (one voice per video, never mixed). One part can only be
    re-read (`vc retake`, same voice, new take).
  - Redo a scene: only the language being edited changes. "Redo the Spanish too" rewrites that one scene in the
    other language from the edited one (a native rewrite by the brain, not a word-for-word translation).
  - Rendering is scene by scene (core/segclips.py), so a redo re-voices and re-renders only the picked parts.
  - FilmCraft: hand edits stay. When the project was edited by hand, only the redone clips are swapped in
    (and the clips after them move by the change in length); a copy of the project goes to edit/kept/ first.

    vc edit voices --lang es                                         # narrators to pick from
    vc edit voice topics\\x --lesson 01-a --lang es --voice maria      # whole video, then rebuild
    vc edit redo topics\\x --lesson 01-a --lang en --segment s03 --also es
"""

from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path

from . import cache, config

VOICE_FILE = "voice.json"            # in the lesson folder: {"es": "maria"}; no entry = the channel narrator
NAME = re.compile(r"[A-Za-z0-9_-]{1,40}")
TICKS = 254016000000                 # FilmCraft time unit per second (as in its .fcproj files)


# ----------------------------------------------------------------------------- voice (whole video)
def voices_dir(lang: str) -> Path:
    return config.ROOT / "library" / "voices" / lang


def voices(lang: str) -> list[dict]:
    """Narrators for a language: library/voices/<lang>/<name>.wav with its transcript <name>.txt beside it.
    "anchor" is the channel narrator (the default)."""
    d = voices_dir(lang)
    out = []
    for w in sorted(d.glob("*.wav")) if d.is_dir() else []:
        if w.with_suffix(".txt").exists() and NAME.fullmatch(w.stem):
            out.append({"name": w.stem, "default": w.stem == "anchor", "path": str(w)})
    return out


def voice_override(ldir: Path, lang: str) -> Path | None:
    """The narrator the editor set for this video, or None (the channel's)."""
    try:
        name = json.loads((Path(ldir) / VOICE_FILE).read_text(encoding="utf-8")).get(lang)
    except (OSError, ValueError):
        return None
    if not name or not NAME.fullmatch(str(name)) or name == "anchor":
        return None
    w = voices_dir(lang) / f"{name}.wav"
    return w if w.exists() and w.with_suffix(".txt").exists() else None


def set_voice(ldir: Path, lang: str, name: str | None) -> dict:
    """Use `name` for the whole video in `lang` (None or "anchor": back to the channel narrator). Every line is
    voiced again on the next build: the voice cache key holds the narrator's hash."""
    if not re.fullmatch(r"[a-z]{2}", lang or ""):
        raise ValueError("bad language")
    if name and name != "anchor":
        if not NAME.fullmatch(name) or name not in {v["name"] for v in voices(lang)}:
            raise ValueError(f"no narrator '{name}' for {lang}: put {name}.wav and {name}.txt in library/voices/{lang}/")
    f = Path(ldir) / VOICE_FILE
    try:
        cur = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cur = {}
    if name and name != "anchor":
        cur[lang] = name
    else:
        cur.pop(lang, None)
    if cur:
        f.write_text(json.dumps(cur, indent=1) + "\n", encoding="utf-8")
    else:
        f.unlink(missing_ok=True)
    return {"lang": lang, "voice": cur.get(lang, "anchor")}


# ----------------------------------------------------------------------------- redo a scene in another language
def other_segment(script: dict, sid: str) -> dict:
    seg = next((s for s in script.get("segments", []) if s.get("id") == sid), None)
    if seg is None:
        raise ValueError(f"no segment {sid}")
    return seg


def redo_in(cfg: dict, ldir: Path, sid: str, src_lang: str, lang: str, brain=None, log=print) -> dict:
    """Rewrite scene `sid` of the `lang` script from the edited `src_lang` scene (same id, same picture plan,
    narration written natively). Only that scene changes; the old script goes to history/. Returns the scene."""
    from brain import prompts, schemas
    from brain.llm import Brain
    src = json.loads((ldir / f"script.{src_lang}.json").read_text(encoding="utf-8-sig"))
    f = ldir / f"script.{lang}.json"
    raw = f.read_text(encoding="utf-8-sig")
    dst = json.loads(raw)
    edited, old = other_segment(src, sid), other_segment(dst, sid)
    brain = brain or Brain(cfg, "writer", log)
    res = brain.ask_json(prompts.native_segment(edited, old, dst, lang), prompts.SYSTEM, schemas.NATIVE_SEGMENT)
    new = dict(res["segment"], id=sid)
    if "visual" not in new and "visual" in edited:
        new["visual"] = edited["visual"]
    old.clear()
    old.update(new)
    dst.pop("approved", None)
    dst["approved"] = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "by": f"owner (redo {sid} from {src_lang})"}
    from core import build
    dst["approved"]["hash"] = build.script_hash(dst)
    keep_history(f, raw)
    f.write_text(json.dumps(dst, indent=2, ensure_ascii=False), encoding="utf-8")
    log(f"{lang} {sid} rewritten from {src_lang} ({getattr(brain, 'used', '?')})")
    return new


def keep_history(f: Path, raw: str) -> Path:
    hist = f.parent / "history"
    hist.mkdir(exist_ok=True)
    out = hist / f"{f.stem}.{time.strftime('%Y%m%d-%H%M%S')}.json"
    out.write_text(raw, encoding="utf-8")
    return out


# ----------------------------------------------------------------------------- FilmCraft: per-scene clips
def versioned(src: Path, folder: Path, stem: str) -> Path:
    """A content-named copy (hard link when the drive allows) the project can point at: a redo makes a new
    file, so FilmCraft never sees a file change under a media item it already fingerprinted."""
    h = cache.file_hash(src)[:8]
    out = folder / f"{stem}-{h}{src.suffix}"
    if not out.exists():
        folder.mkdir(parents=True, exist_ok=True)
        try:
            out.hardlink_to(src)
        except OSError:
            shutil.copy2(src, out)
    return out


def _seq(proj: dict) -> dict:
    items = proj["project"]["items"]
    return next(v["kind"]["Sequence"] for v in items.values()
                if isinstance(v.get("kind"), dict) and "Sequence" in v["kind"])


def _media_paths(proj: dict) -> dict[int, str]:
    out = {}
    for k, v in proj["project"]["items"].items():
        m = (v.get("kind") or {}).get("Media") if isinstance(v.get("kind"), dict) else None
        if m:
            out[int(k)] = str(((m.get("media") or {}).get("File") or {}).get("path", ""))
    return out


def _tracks(seq: dict) -> list[dict]:
    return [t for k, v in seq.items() if k.endswith("_tracks") and isinstance(v, list) for t in v]


CLIP = re.compile(r"(?:^|/)(s\d{2,3})-([0-9a-f]{8})\.mp4$")
STEM = re.compile(r"(?:^|/)([a-z]+)-([0-9a-f]{8})\.wav$")


def scene_clips(proj: dict) -> dict[str, list[dict]]:
    """{segment id: [timeline clips showing it]} for a per-scene project (media named <sid>-<hash>.mp4)."""
    paths = _media_paths(proj)
    out: dict[str, list[dict]] = {}
    for t in _tracks(_seq(proj)):
        for c in t.get("items", []):
            m = CLIP.search(paths.get(int(c.get("item", -1)), "").replace("\\", "/"))
            if m:
                out.setdefault(m.group(1), []).append(c)
    return out


def is_scene_project(proj: dict) -> bool:
    return bool(scene_clips(proj))


def stale_media(proj: dict, want: dict[str, str]) -> dict[str, str]:
    """{segment id or stem name: its current hash} for clips/stems whose file in the project is not the current one.
    want: {"s03": "<hash8>", "voice": "<hash8>", ...}."""
    have = {}
    for p in _media_paths(proj).values():
        p = p.replace("\\", "/")
        m = CLIP.search(p) or STEM.search(p)
        if m:
            have.setdefault(m.group(1), set()).add(m.group(2))
    return {k: h for k, h in want.items() if k in have and h not in have[k]}


def swap(proj: dict, key: str, new_item: int, new_dur_s: float | None, is_stem: bool = False) -> dict:
    """Point every timeline clip that shows `key` (a segment id, or a stem name) at media item `new_item`.
    A scene clip that was used whole gets the new length, and every clip that starts at or after its old end, on
    every track, moves by the difference, so the owner's cuts after it stay in sync. A stem clip that ran the
    whole sequence gets the new length. Clips the owner trimmed keep their trim. Returns what moved."""
    seq = _seq(proj)
    paths = _media_paths(proj)
    pat = STEM if is_stem else CLIP
    moved, swapped = 0, 0
    shifts = []
    for t in _tracks(seq):
        for c in t.get("items", []):
            m = pat.search(paths.get(int(c.get("item", -1)), "").replace("\\", "/"))
            if not m or m.group(1) != key:
                continue
            old_item_dur = _media_dur(proj, int(c["item"]))
            whole = c.get("source_in", 0) == 0 and old_item_dur and abs(c.get("duration", 0) - old_item_dur) < TICKS // 50
            old_name = (proj["project"]["items"].get(str(c["item"])) or {}).get("name")
            if "name" in c and c["name"] == old_name:     # FilmCraft shows the clip's own name; a name the owner
                c["name"] = (proj["project"]["items"].get(str(new_item)) or {}).get("name", c["name"])   # gave stays
            c["item"] = new_item
            swapped += 1
            if new_dur_s is not None and whole:
                nd = int(round(new_dur_s * TICKS))
                if not is_stem and nd != c["duration"]:
                    shifts.append((c, c["start"] + c["duration"], nd - c["duration"]))
                c["duration"] = nd
    for clip, old_end, delta in shifts:
        for t in _tracks(seq):
            for c in t.get("items", []):
                if c is not clip and c.get("start", 0) >= old_end - TICKS // 1000:
                    c["start"] += delta
                    moved += 1
        for mk in seq.get("markers") or []:       # sequence markers (ours per scene, and the owner's) move too
            if mk.get("start", 0) >= old_end - TICKS // 1000:
                mk["start"] += delta
                moved += 1
    return {"key": key, "swapped": swapped, "moved": moved}


def _media_dur(proj: dict, item: int) -> int | None:
    v = proj["project"]["items"].get(str(item)) or {}
    m = (v.get("kind") or {}).get("Media") if isinstance(v.get("kind"), dict) else None
    return ((m or {}).get("info") or {}).get("duration")
