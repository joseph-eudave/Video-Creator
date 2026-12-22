"""Video editor: change a finished video without remaking all of it.

Rules (the owner's picks, 2026-12):
  - Voice: a new narrator applies to the whole video in every language (one voice, never mixed). One part can only be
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

VOICE_FILE = "voice.json"            # in the lesson folder: {"es": "maria", "en": "es/maria"}; no entry = the channel narrator
NAME = re.compile(r"[A-Za-z0-9_-]{1,40}")
TICKS = 254016000000                 # FilmCraft time unit per second (as in its .fcproj files)


# ----------------------------------------------------------------------------- voice (whole video)
def voices_dir(lang: str) -> Path:
    return config.ROOT / "library" / "voices" / lang


def voices(lang: str) -> list[dict]:
    """Narrators that can read a language: library/voices/<lang>/<name>.wav with its transcript <name>.txt beside it,
    then the takes of other languages and the generated voices as "<their lang>/<name>". Plain "anchor" is the
    channel narrator (the default): whatever Settings has chosen."""
    own, rest = [], []
    root = voices_dir(lang).parent
    for d in sorted(root.iterdir()) if root.is_dir() else []:
        if not (d.is_dir() and re.fullmatch(r"[a-z]{2}", d.name)):
            continue
        for w in sorted(d.glob("*.wav")):
            if not (w.with_suffix(".txt").exists() and NAME.fullmatch(w.stem)):
                continue
            if d.name == lang:
                own.append({"name": w.stem, "default": w.stem == "anchor", "path": str(w)})
            if d.name != lang or w.stem == "anchor":
                rest.append({"name": f"{d.name}/{w.stem}", "default": False, "path": str(w)})
    return own + rest


def voice_name(ldir: Path, lang: str) -> str:
    """The voice set for this video as voices() names it, "anchor" when it is the channel's."""
    try:
        name = json.loads((Path(ldir) / VOICE_FILE).read_text(encoding="utf-8")).get(lang)
    except (OSError, ValueError):
        return "anchor"
    return name if voice_override(ldir, lang) else "anchor"


def voice_override(ldir: Path, lang: str) -> Path | None:
    """The narrator the editor set for this video, or None (the channel's)."""
    try:
        name = json.loads((Path(ldir) / VOICE_FILE).read_text(encoding="utf-8")).get(lang)
    except (OSError, ValueError):
        return None
    ref, _, stem = str(name or "").rpartition("/")
    if name == "anchor" or not NAME.fullmatch(stem) or not re.fullmatch(r"[a-z]{2}", ref or lang):
        return None
    w = voices_dir(ref or lang) / f"{stem}.wav"
    return w if w.exists() and w.with_suffix(".txt").exists() else None


def set_voice(ldir: Path, lang: str, name: str | None) -> dict:
    """Use `name` (as voices(lang) lists it) for the whole video in every language (None or "anchor": back to the
    channel narrator). Every line is voiced again on the next build: the voice cache key holds the narrator's hash.
    A narrator's own take in a language reads that language."""
    if not re.fullmatch(r"[a-z]{2}", lang or ""):
        raise ValueError("bad language")
    langs = list(dict.fromkeys([lang, *config.load().get("languages", []),
                                *(x.stem.split(".", 1)[1] for x in Path(ldir).glob("script.??.json"))]))
    if name and name != "anchor":
        if name not in {v["name"] for v in voices(lang)}:
            raise ValueError(f"no narrator '{name}' for {lang}: put {name}.wav and {name}.txt in library/voices/{lang}/")
    f = Path(ldir) / VOICE_FILE
    try:
        cur = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cur = {}
    ref, _, stem = (name or "anchor").rpartition("/")
    for x in langs:
        if name and name != "anchor":
            own = stem != "anchor" and stem in {v["name"] for v in voices(x)}
            cur[x] = stem if own else f"{ref or lang}/{stem}"
        else:
            cur.pop(x, None)
    if cur:
        f.write_text(json.dumps(cur, indent=1) + "\n", encoding="utf-8")
    else:
        f.unlink(missing_ok=True)
    return {"lang": lang, "voice": cur.get(lang, "anchor"), "languages": langs}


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


# ----------------------------------------------------------------------------- Editor tab: change part of a video in words
ASPECTS = ("script", "voice", "animation", "effects")
FIELDS = {"script": ("narration", "on_screen"), "voice": ("reread",), "animation": ("visual",),
          "effects": ("sfx", "sfx_off")}
EDITS_DIR = "edits"                   # in the lesson folder: one JSON per proposal
EDIT_ID = re.compile(r"\d{8}-\d{6}-[a-z]{2}")


def scenes_in(timing: dict, start_s: float, end_s: float) -> list[str]:
    """Segment ids a waveform selection covers (any overlap over 0.05 s). A click (start == end) picks the scene
    under it."""
    a, b = sorted((float(start_s), float(end_s)))
    out = []
    for t in (timing or {}).get("segments", []):
        s0 = float(t.get("start_s", 0))
        s1 = s0 + float(t.get("fit_s") or t.get("speech_s") or 0)
        if (b - a < 0.05 and s0 <= a < s1) or min(b, s1) - max(a, s0) > 0.05:
            out.append(t["id"])
    return out


def peaks(ffmpeg: str, media: Path, cache_file: Path, n: int = 1600) -> dict:
    """Waveform peaks for the Editor tab (wavesurfer.js draws them without decoding the whole video in the
    browser): n absolute maxima in 0..1 over the sound of `media`, cached beside it by the file's hash."""
    import array
    import subprocess
    h = cache.file_hash(media)
    try:
        old = json.loads(cache_file.read_text(encoding="utf-8"))
        if old.get("media") == h and len(old.get("peaks", [])) == n:
            return old
    except (OSError, ValueError):
        pass
    rate = 2000
    r = subprocess.run([ffmpeg, "-v", "error", "-i", str(media), "-vn", "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"],
                       capture_output=True, check=True)
    pcm = array.array("h")
    pcm.frombytes(r.stdout[: len(r.stdout) // 2 * 2])
    step = max(1, len(pcm) // n)
    out = [round(max((abs(x) for x in pcm[i:i + step]), default=0) / 32768, 3) for i in range(0, step * n, step)]
    top = max(out, default=0) or 1
    data = {"media": h, "duration": round(len(pcm) / rate, 3), "peaks": [round(x / top, 3) for x in out]}
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(data), encoding="utf-8")
    return data


def keep_only(changes: list[dict], sids: list[str], aspects: list[str]) -> list[dict]:
    """The brain's changes cut down to the picked scenes and the fields the owner allowed."""
    ok = {f for a in aspects for f in FIELDS.get(a, ())}
    out = []
    for c in changes or []:
        if not isinstance(c, dict) or c.get("id") not in sids:
            continue
        kept = {k: v for k, v in c.items() if k in ok}
        if kept.get("reread") is False:
            kept.pop("reread")
        if kept:
            out.append({"id": c["id"], **kept})
    return out


def propose(cfg: dict, ldir: Path, lang: str, sids: list[str], aspects: list[str], request: str, brain=None,
            log=print) -> dict:
    """Ask the brain for the owner's change to the selected scenes; nothing is written to the script. The
    proposal (before/after per scene) is kept in the lesson's edits/ folder until the owner applies it."""
    from brain import prompts, schemas
    from visuals import beats
    aspects = [a for a in ASPECTS if a in (aspects or [])]
    if not aspects:
        raise ValueError("pick what may change: script, voice, animation or effects")
    request = re.sub(r"\s+", " ", str(request or "")).strip()
    if not request or len(request) > 2000:
        raise ValueError("say what to change (up to 2000 characters)")
    f = ldir / f"script.{lang}.json"
    sc = json.loads(f.read_text(encoding="utf-8-sig"))
    segs = sc.get("segments", [])
    picked = [s for s in segs if s.get("id") in sids]
    if not picked:
        raise ValueError("the selection covers no scene")
    idx = [n for n, s in enumerate(segs) if s.get("id") in sids]
    near = [{"id": s["id"], "narration": s.get("narration")} for s in segs[max(0, idx[0] - 2):idx[-1] + 3]
            if s.get("id") not in sids]
    names = ["anchor", *[v["name"] for v in voices(lang) if v["name"] != "anchor"]]
    if brain is None:
        from brain.llm import Brain
        brain = Brain(cfg, "writer", log)
    res = brain.ask_json(prompts.edit_scenes(picked, near, request, aspects, lang, names), prompts.SYSTEM,
                         schemas.EDIT_SCENES)
    changes = keep_only(res.get("scenes"), [s["id"] for s in picked], aspects)
    narrator = res.get("narrator") if "voice" in aspects and res.get("narrator") in names else None
    by = {s["id"]: s for s in segs}
    rows = []
    for c in changes:
        before = by[c["id"]]
        after = json.loads(json.dumps(before))
        for k, v in c.items():
            if k in ("id", "reread", "sfx_off"):
                continue
            after[k] = v
        if c.get("sfx_off"):
            after.pop("sfx", None)
        notes = beats.repair([after]) if "visual" in c else []
        rows.append({"id": c["id"], "before": before, "after": after, "reread": bool(c.get("reread")),
                     "problems": beats.check([after]), "notes": notes})
    from core import build
    pid = f"{time.strftime('%Y%m%d-%H%M%S')}-{lang}"
    out = {"id": pid, "lang": lang, "request": request, "aspects": aspects, "scenes": [s["id"] for s in picked],
           "note": str(res.get("note") or "")[:500], "narrator": narrator, "changes": rows,
           "base": build.script_hash(sc), "by": getattr(brain, "used", None)}
    d = ldir / EDITS_DIR
    d.mkdir(exist_ok=True)
    (d / f"{pid}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    return out


def load_proposal(ldir: Path, pid: str) -> dict:
    if not EDIT_ID.fullmatch(str(pid or "")):
        raise ValueError("bad proposal id")
    try:
        return json.loads((ldir / EDITS_DIR / f"{pid}.json").read_text(encoding="utf-8"))
    except OSError as e:
        raise ValueError(f"no proposal {pid}") from e


def apply(ldir: Path, pid: str, anyway: bool = False) -> dict:
    """Write an accepted proposal into the script (the old one goes to history/) and approve it. Refused when
    the script changed since the proposal was made, or (unless `anyway`) when a new beat can't be drawn.
    Returns what the build has to do: changed scenes, lines to re-read, and a new narrator."""
    from core import build
    p = load_proposal(ldir, pid)
    if p.get("applied"):
        raise ValueError("this proposal was already applied")
    lang = p["lang"]
    f = ldir / f"script.{lang}.json"
    raw = f.read_text(encoding="utf-8-sig")
    sc = json.loads(raw)
    if build.script_hash(sc) != p.get("base"):
        raise ValueError("the script changed since this proposal was made; ask again")
    bad = [f"{c['id']}: {e}" for c in p["changes"] for e in c.get("problems") or []]
    if bad and not anyway:
        raise ValueError("can't be drawn as proposed (it would show text): " + "; ".join(bad))
    by = {s["id"]: s for s in sc.get("segments", [])}
    changed, reread = [], []
    for c in p["changes"]:
        seg = by.get(c["id"])
        if seg is None:
            continue
        same_line = (c["after"].get("narration") or "").strip() == (seg.get("narration") or "").strip()
        if c.get("reread") and same_line:               # a changed line is voiced again by the build itself
            reread.append(c["id"])
        if c["after"] != c["before"]:
            seg.clear()
            seg.update(c["after"])
            changed.append(c["id"])
    if changed:
        keep_history(f, raw)
        sc["approved"] = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "by": f"owner (editor, {pid})"}
        sc["approved"]["hash"] = build.script_hash(sc)
        f.write_text(json.dumps(sc, indent=2, ensure_ascii=False), encoding="utf-8")
        from . import owner_input                       # an approved rewrite is the owner's own input
        owner_input.add(ldir, "rewrite", f"Editor proposal {pid} ({', '.join(changed)}): "
                        f"{p.get('request') or 'changes applied'}", lang=lang, segment=changed[0],
                        by="owner (editor)")
    if p.get("narrator"):
        set_voice(ldir, lang, p["narrator"])
    p["applied"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    (ldir / EDITS_DIR / f"{pid}.json").write_text(json.dumps(p, indent=1, ensure_ascii=False), encoding="utf-8")
    return {"lang": lang, "changed": changed, "reread": reread, "narrator": p.get("narrator"),
            "text_changed": [c for c in changed if (by[c].get("narration") or "") !=
                             (next(x for x in p["changes"] if x["id"] == c)["before"].get("narration") or "")]}
