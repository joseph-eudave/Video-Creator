"""Library index (M4): every audio file under library/ with tags, length and licence, searchable.

    vc library index          rebuild the library index (.zwork/library-index.json, one per PC, not in git)
    vc library find impact    best matches for a tag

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
INDEX = config.ROOT / ".zwork" / "library-index.json"   # per PC: sizes, times and lengths differ between PCs
LEGACY_INDEX = LIB / "index.json"                         # the old shared copy, read once to save re-probing
AUDIO = {".wav", ".flac", ".ogg", ".mp3", ".aif", ".aiff"}
SYN = {"impacts": "impact", "hits": "hit", "whooshes": "whoosh", "swooshes": "whoosh", "swoosh": "whoosh",
       "risers": "rise", "riser": "rise", "rises": "rise", "clicks": "click", "pops": "pop", "boom": "impact",
       "hit": "impact", "transitions": "whoosh", "ui": "click", "blip": "click", "ding": "chime", "bell": "chime"}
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


def build(log=print) -> dict:
    base = json.loads((LIB / "LICENCE.json").read_text(encoding="utf-8-sig")) if (LIB / "LICENCE.json").exists() else {}
    old = {}
    for src in (INDEX, LEGACY_INDEX):
        if src.exists():
            try:
                old = {r["path"]: r for r in json.loads(src.read_text(encoding="utf-8"))["files"]}
                break
            except (ValueError, KeyError):
                old = {}
    files = []
    for f in sorted(LIB.rglob("*")):
        if f.suffix.lower() not in AUDIO or not f.is_file() or "tex-cache" in f.parts:
            continue
        rel = f.relative_to(LIB)
        side = f.with_name(f.name + ".licence.json")
        meta = json.loads(side.read_text(encoding="utf-8-sig")) if side.exists() else {}
        if not side.exists() and rel.parts[:2] == ("sfx", "generated"):   # model output: the owner's
            meta = {"licence": "unknown", "commercial_ok": False}         # declaration does not cover it
        st = f.stat()
        key = f"{st.st_size}:{int(st.st_mtime)}"
        prev = old.get(rel.as_posix())
        secs = prev["seconds"] if prev and prev.get("key") == key else _seconds(f)
        files.append({"path": rel.as_posix(), "kind": rel.parts[0] if len(rel.parts) > 1 else "other",
                      "tags": _tags(rel, meta.get("tags", [])), "seconds": secs, "key": key,
                      "licence": meta.get("licence") or base.get("licence", "unknown"),
                      "commercial_ok": bool(meta.get("commercial_ok", base.get("commercial_ok", False))),
                      "credit_line": meta.get("credit_line") if meta.get("attribution_required") else None,
                      "source_url": meta.get("source_url") or base.get("source_url")})
    idx = {"built_with": "pipeline/sound/sfxlib.py", "count": len(files), "files": files}
    INDEX.parent.mkdir(parents=True, exist_ok=True)
    tmp = INDEX.with_suffix(".tmp")
    tmp.write_text(json.dumps(idx, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(INDEX)
    log(f"library index: {len(files)} audio files")
    return idx


def load() -> dict:
    if not INDEX.exists():
        return build(log=lambda *_: None)
    try:
        return json.loads(INDEX.read_text(encoding="utf-8"))
    except ValueError:
        return build(log=lambda *_: None)


def find(tag: str, kind: str = "sfx", max_s: float | None = 4.0, idx: dict | None = None) -> list[dict]:
    """Files whose tags contain the tag (or a word of it), short enough, commercially usable; best first."""
    idx = idx or load()
    want = [w for w in re.split(r"[^a-z]+", tag.lower()) if w]
    want = [SYN.get(w, w) for w in want]
    hits = []
    for r in idx.get("files", []):
        if r["kind"] != kind or not r["commercial_ok"]:
            continue
        if max_s and r.get("seconds") and r["seconds"] > max_s:
            continue
        if not (LIB / r["path"]).exists():           # index older than the folder (file moved or deleted)
            continue
        score = sum(2 if w == r["tags"][-1] else 1 for w in want if w in r["tags"])
        if score:
            hits.append((score, r))
    return [r for _, r in sorted(hits, key=lambda x: (-x[0], x[1]["path"]))]


def pick(tag: str, salt: str, kind: str = "sfx", idx: dict | None = None) -> dict | None:
    """Deterministic choice among the best matches, varied per lesson (salt) so videos don't all sound alike."""
    hits = find(tag, kind, idx=idx)
    if not hits:
        return None
    top = hits[:max(1, min(len(hits), 6))]
    return top[int(hashlib.sha256((salt + tag).encode()).hexdigest()[:6], 16) % len(top)]
