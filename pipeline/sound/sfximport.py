"""Sound library import (free recorded packs): normalise downloaded packs into the sound library.

    vc library sources              the packs we know (pipeline/sound/sfx_sources.json), licence and state
    vc library import <name>|all    normalise raw/<pack> into packs/<name>/ with a .licence.json beside each file
    vc library credits              write CREDITS.md and credits.json at the library root (for publishing)

The sound library is this project's library/sfx (config `library.sound_library`; the owner's shared library
folder, synced between PCs, never in git):

    raw/<pack>/...            the downloads as they came (zips, a git clone, folders); kept so an import can be
                              redone. A pack the owner unpacked straight into library/sfx (a Sonniss bundle
                              folder) is read where it is; its `raw` pattern is looked up in raw/ and then at the root.
    packs/<source>/<name>.wav normalised: 48 kHz 16-bit WAV, silence trimmed, loudest 150 ms at TARGET_DB,
                              peaks at or under PEAK_DB; <name>.wav.licence.json holds licence, source, tags,
                              length, loudness, sync point and the harshness numbers (sound/sfxcheck.py)
    CREDITS.md, credits.json  every source with its licence and credit line (vc library credits)

The sfx stage finds these files through the library index (sound/sfxlib.py) and picks one per cue.
Guide: pipeline/sound/SFX_LIBRARY_GUIDE.md. Pure numpy plus ffmpeg (to decode OGG/MP3 and resample) and 7-Zip
(only for .7z packs); tests use small WAV files and need neither.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

import numpy as np

from core import config

from . import sfxcheck, variety

SOURCES_FILE = Path(__file__).with_name("sfx_sources.json")
DEFAULT_ROOT = "library/sfx"
PACKS = "packs"
AUDIO = {".wav", ".ogg", ".mp3", ".flac", ".aif", ".aiff"}
SR = 48000
TARGET_DB = -18.0        # loudest 150 ms (RMS, dBFS) after normalising: every file sits at about the same level
PEAK_DB = -1.0           # ... unless that would push a peak over this
SILENCE_DB = -60.0       # trim leading and trailing audio quieter than this
MAX_S = 30.0             # longer files (ambiences) are cut here with a fade
WINDOW_S = 0.150


def load_sources() -> dict:
    return json.loads(SOURCES_FILE.read_text(encoding="utf-8"))


def library_root(cfg: dict | None = None) -> Path:
    cfg = cfg if cfg is not None else config.load()
    return config.local((cfg.get("library") or {}).get("sound_library") or DEFAULT_ROOT)


def raw_paths(root: Path, src: dict) -> list[Path]:
    """The downloads of a source: its `raw` (a file, folder or glob) under root/raw, else under root itself."""
    for base in (Path(root) / "raw", Path(root)):
        pat = base / src["raw"]
        found = sorted(pat.parent.glob(pat.name)) if any(c in pat.name for c in "*?[") else ([pat] if pat.exists() else [])
        if found:
            return found
    return []


def raw_dirs(root: Path, sources: dict | None = None) -> list[Path]:
    """Folders that hold downloads, not finished sounds: root/raw and every source folder found at the root.
    The library index skips them (only the normalised copies in packs/ are picked)."""
    out = [Path(root) / "raw"]
    for s in (sources or load_sources())["sources"].values():
        out += [p for p in raw_paths(root, s) if p.is_dir() and p.parent == Path(root)]
    return out


# ---- the audio itself -------------------------------------------------------------------------------------

def _mono(x: np.ndarray) -> np.ndarray:
    return np.atleast_2d(x).mean(axis=0)


def loudest_db(x: np.ndarray, sr: int, window_s: float = WINDOW_S) -> float:
    """RMS of the loudest `window_s` of the sound, in dBFS (the short-term level a viewer hears)."""
    m = _mono(x)
    n = max(1, int(sr * window_s))
    if len(m) <= n:
        r = float(np.sqrt(np.mean(m ** 2))) if len(m) else 0.0
    else:
        c = np.concatenate([[0.0], np.cumsum(m ** 2)])
        r = float(np.sqrt(np.max(c[n:] - c[:-n]) / n))
    return round(20 * np.log10(max(r, 1e-9)), 2)


def sync_point(x: np.ndarray, sr: int) -> float:
    """Seconds from the start to the loudest 10 ms: where a hit lands or a whoosh peaks. The sfx stage puts
    this point on the moment, not the file's first sample."""
    m = np.abs(_mono(x))
    n = max(1, int(sr * 0.010))
    if len(m) <= n:
        return 0.0
    c = np.concatenate([[0.0], np.cumsum(m ** 2)])
    e = c[n:] - c[:-n]
    return round(float(np.argmax(e) + n / 2) / sr, 3)


def trim(x: np.ndarray, sr: int, floor_db: float = SILENCE_DB, max_s: float = MAX_S) -> np.ndarray:
    """Cut silence before and after (5 ms kept before, 20 ms after, short fades), and cap the length."""
    y = np.atleast_2d(np.asarray(x, dtype=np.float64))
    a = np.max(np.abs(y), axis=0)
    loud = np.flatnonzero(a > 10 ** (floor_db / 20))
    if not len(loud):
        return y[:, :0]
    i0 = max(0, int(loud[0]) - int(sr * 0.005))
    i1 = min(y.shape[1], int(loud[-1]) + int(sr * 0.020))
    i1 = min(i1, i0 + int(sr * max_s))
    y = y[:, i0:i1].copy()
    fin = min(y.shape[1], int(sr * 0.002)) if i0 > 0 else 0
    if fin > 1:
        y[:, :fin] *= np.linspace(0, 1, fin)
    fout = min(y.shape[1], int(sr * (0.5 if i1 - i0 >= int(sr * max_s) else 0.010)))
    if fout > 1:
        y[:, -fout:] *= np.linspace(1, 0, fout)
    return y


def normalise(x: np.ndarray, sr: int) -> tuple[np.ndarray, dict]:
    """(trimmed, levelled audio, facts): loudest 150 ms at TARGET_DB, peaks at or under PEAK_DB."""
    y = trim(x, sr)
    if y.shape[1] < int(sr * 0.01):
        return y, {"seconds": 0.0}
    if y.shape[0] > 2:
        y = y[:2]
    peak = float(np.max(np.abs(y))) or 1e-9
    gain_db = min(TARGET_DB - loudest_db(y, sr), PEAK_DB - 20 * np.log10(peak))
    y = np.clip(y * 10 ** (gain_db / 20), -1, 1)
    return y, {"seconds": round(y.shape[1] / sr, 3), "loud_db": loudest_db(y, sr),
               "peak_db": round(20 * np.log10(float(np.max(np.abs(y))) or 1e-9), 2),
               "sync_s": sync_point(y, sr), "gain_db": round(float(gain_db), 2)}


def decode(path: Path, ffmpeg: str | None) -> tuple[np.ndarray, int]:
    """(channels, samples) at 48 kHz. A 48 kHz WAV is read directly; anything else goes through ffmpeg."""
    path = Path(path)
    if path.suffix.lower() == ".wav":
        try:
            x, sr = variety._read(path, None)
            if sr == SR:
                return x, sr
        except Exception:                                            # noqa: BLE001
            pass
    if not ffmpeg:
        raise RuntimeError(f"ffmpeg is needed to read {path.name}")
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "x.wav"
        subprocess.run([ffmpeg, "-v", "error", "-y", "-i", str(path), "-ar", str(SR), "-c:a", "pcm_s24le", str(tmp)],
                       check=True, capture_output=True, timeout=120)
        return variety._read(tmp, None)


# ---- the packs ----------------------------------------------------------------------------------------------

def _matches(rel: str, pats: list[str]) -> bool:
    low = rel.lower()
    return any(p.lower() in low for p in pats or [])


def _wanted(rel: str, src: dict) -> bool:
    if Path(rel).suffix.lower() not in AUDIO or "__macosx" in rel.lower():
        return False
    if _matches(rel, src.get("skip", [])):
        return False
    return not src.get("include") or _matches(Path(rel).name, src["include"]) or _matches(rel, src["include"])


def _safe(rel: str) -> str:
    parts = [p for p in Path(rel).with_suffix("").parts if p.lower() not in ("audio", "sounds", "new folder", "ogg", "wav")]
    name = "-".join(parts[-2:]) if len(parts) > 1 else (parts[0] if parts else "sound")
    name = name.replace("#", "n")
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name).strip("_.") or "sound"


def _members(name: str, src: dict, root: Path, work: Path):
    """(relative name in the pack, local file to read, extra sidecar facts) for every wanted file of a pack."""
    kind = src.get("kind", "zip")
    found = raw_paths(root, src)
    if kind == "wyzowl":
        if not found:
            return
        raw = found[0]
        data = json.loads((raw / "sounds.json").read_text(encoding="utf-8"))
        for s in data.get("sounds", []):
            if not _wanted(s["file"], src):
                continue
            extra = {"tags": list(dict.fromkeys([*(s.get("tags") or []), s.get("category", "")])),
                     "description": s.get("description"), "use_for": s.get("use_for"), "avoid_for": s.get("avoid_for"),
                     "pack_id": s.get("id"), "tier": (s.get("level") or {}).get("tier"),
                     "pack_sync_s": (s.get("sync") or {}).get("at"), "fits_seconds": s.get("fits_seconds")}
            yield s["id"], raw / s["file"], extra
        return
    for arc in found:
        if arc.is_dir():                                     # a folder: every wanted file in it
            for f in sorted(arc.rglob("*")):
                rel = f.relative_to(arc).as_posix()
                if f.is_file() and _wanted(rel, src):
                    yield rel, f, {}
            continue
        if kind == "7z":
            seven = config.find_tool("7z") or shutil.which("7z") or shutil.which("7za")
            if not seven:
                raise RuntimeError("7-Zip is needed for .7z packs (scoop install 7zip)")
            out = work / arc.stem
            subprocess.run([seven, "x", "-y", f"-o{out}", str(arc)], check=True, capture_output=True, timeout=600)
            for f in sorted(out.rglob("*")):
                rel = f.relative_to(out).as_posix()
                if f.is_file() and _wanted(rel, src):
                    yield rel, f, {}
            continue
        with zipfile.ZipFile(arc) as z:
            for info in z.infolist():
                rel = info.filename
                if info.is_dir() or not _wanted(rel, src):
                    continue
                dest = work / hashlib.sha1(f"{arc.name}|{rel}".encode()).hexdigest()[:12] / Path(rel).name
                dest.parent.mkdir(parents=True, exist_ok=True)
                with z.open(info) as a, open(dest, "wb") as b:
                    shutil.copyfileobj(a, b)
                yield rel, dest, {}


def sidecar(name: str, src: dict, rel: str, facts: dict, extra: dict, metrics: dict | None) -> dict:
    words = [w for w in re.split(r"[^a-z]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", Path(rel).stem).lower()) if len(w) > 1]
    tags = list(dict.fromkeys([*(extra.get("tags") or []), *(src.get("tags") or []), *words]))
    side = {"licence": src["licence"], "commercial_ok": True, "source": name, "source_title": src.get("title"),
            "source_url": src.get("source_url"), "licence_url": src.get("licence_url"),
            "attribution_required": bool(src.get("attribution_required", False)),
            "credit_line": src.get("credit_line"), "original": rel, "tags": [t for t in tags if t],
            **facts, "harsh": metrics}
    if src.get("conditions"):
        side["conditions"] = src["conditions"]
    if src.get("page_url") and "/" in rel:                    # one folder per page (an OpenGameArt entry)
        side["source_url"] = src["page_url"].format(folder=rel.split("/")[0])
        if (src.get("authors") or {}).get(rel.split("/")[0]):
            side["author"] = src["authors"][rel.split("/")[0]]
    if src.get("priority"):
        side["priority"] = int(src["priority"])
    for k in ("description", "use_for", "avoid_for", "pack_id", "tier", "fits_seconds"):
        if extra.get(k):
            side[k] = extra[k]
    if extra.get("pack_sync_s") is not None and facts.get("seconds"):   # the pack's own sync point, moved by the trim
        side["sync_s"] = round(min(facts["seconds"], max(0.0, float(extra["pack_sync_s"]) - facts.get("trimmed_s", 0.0))), 3)
    return {k: v for k, v in side.items() if v is not None}


def import_source(name: str, root: Path | None = None, ffmpeg: str | None = None, force: bool = False,
                  log=print, sources: dict | None = None) -> dict:
    """Normalise one pack from root/raw into root/sfx/<name>/. Files already imported are kept (force: redo).
    A broken file (clipped noise, silence) is left out; a harsh one is kept with its numbers in the sidecar,
    and the picker skips it for tags it is too harsh for."""
    srcs = (sources or load_sources())["sources"]
    if name not in srcs:
        raise KeyError(f"unknown source '{name}' (vc library sources)")
    src = srcs[name]
    today = datetime.date.today().isoformat()
    root = Path(root) if root else library_root()
    out_dir = root / PACKS / name
    rep = {"source": name, "imported": 0, "kept": 0, "broken": 0, "harsh": 0, "failed": 0, "removed": 0, "missing": False}
    if not raw_paths(root, src):
        rep["missing"] = True
        log(f"library: {name}: nothing at {root / 'raw' / src['raw']}" +
            (" (download it by hand: " + src.get("get", "") + ")" if src.get("manual") else f" (get it: {src.get('get', '')})"))
        return rep
    with tempfile.TemporaryDirectory() as td:
        wanted = set()
        for rel, f, extra in _members(name, src, root, Path(td)):
            out = out_dir / f"{_safe(rel)}.wav"
            wanted.add(out.name)
            side_p = out.with_name(out.name + ".licence.json")
            if out.exists() and side_p.exists() and not force:
                rep["kept"] += 1
                continue
            try:
                x, sr = decode(f, ffmpeg)
                y, facts = normalise(x, sr)
            except Exception as ex:                                  # noqa: BLE001
                rep["failed"] += 1
                log(f"library: {name}: {rel}: could not read ({str(ex).splitlines()[0][:100]})")
                continue
            # judged as downloaded: levelling hides a clipped or full-scale noise file
            if not facts.get("seconds") or (why := sfxcheck.broken(x, sr) or sfxcheck.broken(y, sr)):
                rep["broken"] += 1
                log(f"library: {name}: {rel}: left out ({'silent' if not facts.get('seconds') else why})")
                continue
            facts["imported"] = today
            facts["trimmed_s"] = round(max(0, _first_loud(x, sr) - int(sr * 0.005)) / sr, 3)   # silence cut from the start
            metrics = sfxcheck.harsh_metrics(y, sr)
            if sfxcheck.harsh_from(metrics):
                rep["harsh"] += 1
            variety._write(out, y, sr)
            side = sidecar(name, src, rel, facts, extra, metrics)
            side_p.write_text(json.dumps(side, indent=1, ensure_ascii=False), encoding="utf-8")
            rep["imported"] += 1
    for old in sorted(out_dir.glob("*.wav")) if out_dir.is_dir() else []:   # copies the pack's filters now leave out
        if old.name not in wanted:                                          # (normalised copies, never the download)
            old.unlink()
            old.with_name(old.name + ".licence.json").unlink(missing_ok=True)
            rep["removed"] += 1
    log(f"library: {name}: {rep['imported']} imported, {rep['kept']} already there, {rep['removed']} removed, "
        f"{rep['broken']} left out (broken), "
        f"{rep['harsh']} flagged harsh, {rep['failed']} unreadable")
    return rep


def _first_loud(x: np.ndarray, sr: int) -> int:
    a = np.max(np.abs(np.atleast_2d(x)), axis=0)
    loud = np.flatnonzero(a > 10 ** (SILENCE_DB / 20))
    return int(loud[0]) if len(loud) else 0


def credits(root: Path | None = None, sources: dict | None = None) -> dict:
    """CREDITS.md and credits.json at the library root: every source in the library, its licence, how many
    files, and its credit line (required, or optional and welcome). Publishing reads the per-video credit
    lines from the licence stage; this file is the whole-library list (about page, a description footer)."""
    root = Path(root) if root else library_root()
    srcs = (sources or load_sources())["sources"]
    rows = []
    for d in sorted((root / PACKS).glob("*")) if (root / PACKS).is_dir() else []:
        n = len(list(d.glob("*.wav")))
        if not n:
            continue
        s = srcs.get(d.name, {})
        rows.append({"source": d.name, "title": s.get("title", d.name), "files": n, "licence": s.get("licence", "see sidecars"),
                     "licence_url": s.get("licence_url"), "source_url": s.get("source_url"),
                     "attribution_required": bool(s.get("attribution_required", False)),
                     "credit_line": s.get("credit_line"), "conditions": s.get("conditions", [])})
    data = {"built_with": "pipeline/sound/sfximport.py", "sources": rows,
            "required_credits": [r["credit_line"] for r in rows if r["attribution_required"] and r["credit_line"]],
            "optional_credits": [r["credit_line"] for r in rows if not r["attribution_required"] and r["credit_line"]]}
    root.mkdir(parents=True, exist_ok=True)
    (root / "credits.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    md = ["# Sound library credits", "",
          "Made by `vc library credits` (pipeline/sound/sfximport.py). Every source allows commercial use on YouTube, TikTok",
          "and Instagram with no per-use payment. A video's own credits come from its licence stage",
          "(`build/<lang>/licence.json`); only sources marked 'required' must be credited.", "",
          "| Source | Files | Licence | Credit |", "|---|---:|---|---|"]
    for r in rows:
        cr = (f"required: {r['credit_line']}" if r["attribution_required"] else
              f"optional: {r['credit_line']}" if r["credit_line"] else "none")
        md.append(f"| [{r['title']}]({r['source_url']}) | {r['files']} | [{r['licence']}]({r['licence_url']}) | {cr} |")
    conds = [(r["title"], c) for r in rows for c in r["conditions"]]
    if conds:
        md += ["", "## Conditions", ""] + [f"- {t}: {c}" for t, c in conds]
    md += ["", "Optional credit line for a description or the about page:", "",
           "Sound effects: " + ", ".join(dict.fromkeys(data["required_credits"] + data["optional_credits"]))
           if rows else "(empty library)"]
    (root / "CREDITS.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return data


def status(root: Path | None = None, sources: dict | None = None) -> list[dict]:
    root = Path(root) if root else library_root()
    srcs = (sources or load_sources())["sources"]
    out = []
    for name, s in srcs.items():
        have = bool(raw_paths(root, s))
        n = len(list((root / PACKS / name).glob("*.wav"))) if (root / PACKS / name).is_dir() else 0
        out.append({"source": name, "licence": s["licence"], "manual": bool(s.get("manual")), "downloaded": have,
                    "imported": n, "get": s.get("get")})
    return out
