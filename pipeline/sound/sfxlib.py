"""Library index (M4): every audio file under library/ and in the sound library, with tags, length, loudness,
licence and source, searchable.

    vc library index          rebuild the library index (.zwork/library-index.json, one per PC, not in git)
    vc library find impact    best matches for a tag (what a cue would pick from)

One root, `library/` in this project: generated takes, the owner's own files, and the sound library in
library/sfx (free recorded packs normalised by sound/sfximport.py into library/sfx/packs/<source>/; config
`library.sound_library`). Downloads (library/sfx/raw/ and a pack folder unpacked straight into library/sfx)
are not indexed: only their normalised copies are. A sound library configured OUTSIDE library/ is indexed as a
second root, "sound-library". Records carry `root`; resolve(r) gives the file.
find() only returns sounds that FIT the tag: the right length for it (FIT), not harsh for it (the same check
as generated takes, sound/sfxcheck.py), and not a "wrong answer" sound unless that is what was asked (NEGATIVE).

Tags come from the folder names and the file name ("sfx/impacts/Big_Boom_03.wav" -> impacts, impact, big,
boom) plus `tags` in an optional sidecar <file>.licence.json. Licence: the library-wide owner declaration
(library/LICENCE.json) unless a sidecar says otherwise; a sidecar with commercial_ok false keeps the file
out of automatic picks. Free CC0 packs to start the folder: see library/README.md.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import wave
from pathlib import Path

from core import config

LIB = config.ROOT / "library"
SOUND_LIBRARY = "sound-library"
INDEX = config.ROOT / ".zwork" / "library-index.json"   # per PC: sizes, times and lengths differ between PCs
LEGACY_INDEX = LIB / "index.json"                         # the old shared copy, read once to save re-probing
AUDIO = {".wav", ".flac", ".ogg", ".mp3", ".aif", ".aiff"}
SYN = {"impacts": "impact", "hits": "hit", "whooshes": "whoosh", "swooshes": "whoosh", "swoosh": "whoosh",
       "risers": "rise", "riser": "rise", "rises": "rise", "clicks": "click", "pops": "pop", "boom": "impact",
       "hit": "impact", "transitions": "whoosh", "ui": "click", "blip": "click", "ding": "chime", "bell": "chime",
       "swish": "whoosh", "swishes": "whoosh", "swipe": "whoosh", "woosh": "whoosh",
       "swsh": "whoosh", "whsh": "whoosh", "switch": "click", "toggle": "click",
       "tick": "click", "select": "click", "tap": "click", "mouseclick": "click", "button": "click",
       "plop": "pop", "bubble": "pop", "thud": "impact", "knock": "impact",
       "chimes": "chime", "bong": "chime", "success": "chime", "confirmation": "chime", "positive": "chime",
       "shimmer": "chime", "sparkle": "chime", "twinkle": "chime", "ting": "chime",
       "ambiences": "ambience", "ambient": "ambience", "ambiance": "ambience", "amb": "ambience",
       "atmosphere": "ambience", "roomtone": "ambience"}
# A cue tag only gets sounds of a length that suits it (seconds): a click is short, a rise builds.
FIT = {"click": (0.01, 0.8), "pop": (0.02, 1.0), "whoosh": (0.12, 2.0), "impact": (0.05, 3.0),
       "rise": (0.6, 6.0), "chime": (0.12, 3.5), "ambience": (4.0, 60.0)}
# Sounds that mean "wrong", are out of place in a lesson, or do something else than the plain tag (a reverse
# whoosh swells INTO the cut): only picked when the cue asks for one of these words.
NEGATIVE = {"error", "wrong", "negative", "failure", "fail", "deny", "alarm", "alert", "glitch", "laser", "zap",
            "horror", "scream", "creepy", "gore", "weapon", "gun", "explosion", "faller", "fall", "down", "out",
            "close", "minimize", "back", "cough", "vox", "reverse"}
STOP = {"wav", "sfx", "fx", "sound", "sounds", "the", "and", "a", "of", "v1", "v2", "final", "mono", "stereo"}


def _tags(rel: Path, extra: list[str]) -> list[str]:
    words = []
    for part in list(rel.parts[:-1]) + [rel.stem]:
        words += [w for w in re.split(r"[^a-z]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", part).lower()) if len(w) > 1]
    tags = [w for w in words if w not in STOP]
    tags += [SYN[w] for w in tags if w in SYN] + [str(t).lower() for t in extra]
    return list(dict.fromkeys(tags))


def _seconds(f: Path) -> float | None:
    if f.suffix.lower() == ".wav":
        try:
            with wave.open(str(f)) as w:
                return round(w.getnframes() / w.getframerate(), 3)
        except (wave.Error, EOFError):
            pass
    try:
        out = subprocess.run([config.find_tool("ffprobe") or "ffprobe", "-v", "error", "-show_entries", "format=duration",
                              "-of", "csv=p=0", str(f)], capture_output=True, text=True, timeout=20).stdout.strip()
        return round(float(out), 3)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def _inside(p: Path, folder: Path) -> bool:
    try:
        p.resolve().relative_to(folder.resolve())
        return True
    except ValueError:
        return False


def sound_root(cfg: dict | None = None) -> Path | None:
    try:
        from sound import sfximport
        return sfximport.library_root(cfg)
    except Exception:                                                # noqa: BLE001
        return None


def roots(cfg: dict | None = None) -> list[tuple[str, Path]]:
    """(name, folder) of every place sounds are indexed: this project's library/, plus the sound library's
    packs/ when the sound library is configured outside library/."""
    out = [("library", LIB)]
    sl = sound_root(cfg)
    if sl is not None and not _inside(sl, LIB) and (sl / "packs").is_dir():
        out.append((SOUND_LIBRARY, sl / "packs"))
    return out


def _skipped_dirs(cfg: dict | None = None) -> list[Path]:
    """Download folders of the sound library (sfximport.raw_dirs): never indexed."""
    sl = sound_root(cfg)
    if sl is None:
        return []
    try:
        from sound import sfximport
        return [d.resolve() for d in sfximport.raw_dirs(sl)]
    except Exception:                                                # noqa: BLE001
        return [(sl / "raw").resolve()]


def _packed(f: Path, cfg: dict | None = None) -> bool:
    """A normalised pack file (licence only from its own sidecar, never the library-wide declaration)."""
    sl = sound_root(cfg)
    return sl is not None and _inside(f, sl / "packs")


def resolve(r: dict) -> Path:
    """The file of an index record (either root)."""
    for name, folder in roots():
        if r.get("root", "library") == name:
            return folder / r["path"]
    return LIB / r["path"]


def _side(f: Path) -> dict:
    side = f.with_name(f.name + ".licence.json")
    if not side.exists():
        return {}
    try:
        return json.loads(side.read_text(encoding="utf-8-sig"))
    except ValueError:
        return {}


def build(log=print) -> dict:
    base = json.loads((LIB / "LICENCE.json").read_text(encoding="utf-8-sig")) if (LIB / "LICENCE.json").exists() else {}
    old = {}
    for src in (INDEX, LEGACY_INDEX):
        if src.exists():
            try:
                old = {(r.get("root", "library"), r["path"]): r for r in json.loads(src.read_text(encoding="utf-8"))["files"]}
                break
            except (ValueError, KeyError):
                old = {}
    files = []
    skip = _skipped_dirs()
    for root_name, folder in roots():
        for f in sorted(folder.rglob("*")):
            if f.suffix.lower() not in AUDIO or not f.is_file() or "tex-cache" in f.parts:
                continue
            if any(_inside(f, d) for d in skip):                     # downloads: only their normalised copies count
                continue
            rel = f.relative_to(folder)
            meta = _side(f)
            external = root_name != "library" or _packed(f)
            if not meta and (external or rel.parts[:2] == ("sfx", "generated")):   # model output or an unknown
                meta = {"licence": "unknown", "commercial_ok": False}               # file: no declaration covers it
            st = f.stat()
            key = f"{st.st_size}:{int(st.st_mtime)}"
            prev = old.get((root_name, rel.as_posix()))
            secs = meta.get("seconds") or (prev["seconds"] if prev and prev.get("key") == key else _seconds(f))
            kind = "sfx" if root_name != "library" else (rel.parts[0] if len(rel.parts) > 1 else "other")
            rec = {"path": rel.as_posix(), "root": root_name, "kind": kind,
                   "tags": _tags(rel, meta.get("tags", [])), "seconds": secs, "key": key,
                   "licence": meta.get("licence") or ("unknown" if external else base.get("licence", "unknown")),
                   "commercial_ok": bool(meta.get("commercial_ok", False if external else base.get("commercial_ok", False))),
                   "credit_line": meta.get("credit_line") if meta.get("attribution_required") else None,
                   "source_url": meta.get("source_url") or (None if external else base.get("source_url"))}
            for k in ("source", "loud_db", "peak_db", "sync_s", "harsh", "tier", "priority"):
                if meta.get(k) is not None:
                    rec[k] = meta[k]
            files.append(rec)
    idx = {"built_with": "pipeline/sound/sfxlib.py", "count": len(files), "files": files}
    INDEX.parent.mkdir(parents=True, exist_ok=True)
    tmp = INDEX.with_suffix(".tmp")
    tmp.write_text(json.dumps(idx, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(INDEX)
    by = {}
    for r in files:
        by[r.get("source") or r["root"]] = by.get(r.get("source") or r["root"], 0) + 1
    log(f"library index: {len(files)} audio files ({', '.join(f'{k} {v}' for k, v in sorted(by.items()))})")
    return idx


def load() -> dict:
    if not INDEX.exists():
        return build(log=lambda *_: None)
    try:
        return json.loads(INDEX.read_text(encoding="utf-8"))
    except ValueError:
        return build(log=lambda *_: None)


def fits(r: dict, tag: str, max_s: float | None = 4.0) -> str | None:
    """Why a record does not suit a cue tag, or None: wrong length for the tag, harsh for the tag (the same
    limits as generated takes), or a "wrong answer" sound for a cue that did not ask for one."""
    from sound import sfxcheck
    want = {SYN.get(w, w) for w in re.split(r"[^a-z]+", tag.lower()) if w}
    secs = r.get("seconds")
    lo, hi = FIT.get(tag.lower(), (0.0, max_s or 1e9))
    if secs and not (lo <= secs <= hi):
        return f"{secs}s is outside {lo}-{hi}s for {tag}"
    if why := sfxcheck.harsh_from(r.get("harsh"), tag):
        return why
    bad = (NEGATIVE & set(r.get("tags", []))) - want
    if bad:
        return "a " + "/".join(sorted(bad)) + " sound"
    return None


def find(tag: str, kind: str = "sfx", max_s: float | None = 4.0, idx: dict | None = None) -> list[dict]:
    """Files whose tags contain the tag (or a word of it), commercially usable and fit for it (fits()); best
    first: a tag word in the file's own name counts twice (a folder or category word once), then the source's
    priority (sfx_sources.json: packs made for explainer videos first), then the path."""
    idx = idx or load()
    want = [w for w in re.split(r"[^a-z]+", tag.lower()) if w]
    want = [SYN.get(w, w) for w in want]
    hits = []
    for r in idx.get("files", []):
        if r["kind"] != kind or not r["commercial_ok"]:
            continue
        if fits(r, tag, max_s):
            continue
        if not resolve(r).exists():                   # index older than the folder (file moved or deleted)
            continue
        own = set(_tags(Path(Path(r["path"]).name), []))
        score = sum(2 if w in own else 1 for w in want if w in r["tags"])
        if score:
            hits.append((score, r))
    return [r for _, r in sorted(hits, key=lambda x: (-x[0], -int(x[1].get("priority") or 0), x[1].get("root", ""),
                                                      x[1]["path"]))]


def candidates(tag: str, salt: str, n: int, idx: dict | None = None, exclude: set | None = None,
               top: int = 12, recorded_only: bool = False) -> list[dict]:
    """Up to n DIFFERENT fitting files for a tag in one video: from the best `top` matches, in an order that
    changes per lesson (salt), so videos don't all pick the same few sounds. `exclude`: paths already used by
    another tag in this video. recorded_only: leave out generated takes (library/sfx/generated)."""
    hits = [h for h in find(tag, idx=idx) if str(resolve(h)) not in (exclude or set())
            and not (recorded_only and h.get("root", "library") == "library" and h["path"].startswith("sfx/generated/"))]
    if not hits:
        return []
    best = hits[:max(top, n)]
    best.sort(key=lambda h: hashlib.sha256((salt + tag + h["path"]).encode()).hexdigest())
    return best[:max(1, n)]


def pick(tag: str, salt: str, kind: str = "sfx", idx: dict | None = None) -> dict | None:
    """Deterministic choice among the best matches, varied per lesson (salt) so videos don't all sound alike."""
    hits = find(tag, kind, idx=idx)
    if not hits:
        return None
    top = hits[:max(1, min(len(hits), 6))]
    return top[int(hashlib.sha256((salt + tag).encode()).hexdigest()[:6], 16) % len(top)]
