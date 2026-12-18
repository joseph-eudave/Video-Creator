"""Brand kit: the channel's logo, colours, fonts, intro/outro and watermark, saved once and applied to every video.

Open-source check (2026-12-13): no maintained open-source project offers a "brand kit" to plug in. It is a feature
of hosted editors (Canva, Opus Clip, Descript). The parts are ordinary: ffmpeg's overlay and concat filters
(watermark, intro, outro) and the scene's own colours and fonts. So it is a small module here.

- The kit: config/brand/brand.json (shared through git, so both PCs use the same look). Its files (logo, intro,
  outro, font files) live in library/brand/ (synced like the rest of the library). Paths in the kit are relative
  to the repo; nothing outside config/brand/ and library/brand/ is used.
- Saved from the GUI (Settings > Brand kit). The previous kit is set aside in .zwork/brand-kept/ first, so an edit
  is never lost (the kit is owner-edited).
- Applied: colours and fonts in the lesson scene (VC_BRAND, only when they differ from the defaults, so videos made
  before the kit stay cached); watermark, intro and outro in the deliver stage, on the vertical and the horizontal
  copy (apply()); and on Shorts cut from a long video (core/shorts.py).
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import subprocess
import time
from pathlib import Path

from . import config

FILE = config.ROOT / "config" / "brand" / "brand.json"
KEPT = config.ROOT / ".zwork" / "brand-kept"
ASSET_DIRS = ("library/brand", "config/brand")              # the only folders the kit's files may come from
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
CORNERS = ("top-left", "top-right", "bottom-left", "bottom-right")
FAMILY = re.compile(r"^[\w .+-]{0,60}$")

# The colours the lesson scene has always used (plan/brand-direction.md), so an untouched kit changes nothing.
DEFAULT = {
    "name": "Sinwave",
    "colours": {"background": "#0F1726", "text": "#F4F1EA", "muted": "#9AA6B8", "accent": "#FF9F1C",
                "accent2": "#4FD1A5", "accent3": "#FF6B6B"},
    "fonts": {"title": {"family": "", "file": ""}, "captions": {"family": "", "file": ""}},
    "logo": "",
    "watermark": {"enabled": False, "corner": "top-right", "opacity": 0.7, "size": 0.14},
    "intro": {"enabled": False, "file": ""},
    "outro": {"enabled": False, "file": ""},
}
SCENE_KEYS = ("background", "text", "muted", "accent", "accent2", "accent3")


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if k.startswith("_"):
            continue
        out[k] = _merge(out[k], v) if isinstance(out.get(k), dict) and isinstance(v, dict) else v
    return out


def load(path: Path | None = None) -> dict:
    """The kit: the defaults with the saved kit on top (unknown or broken values are left to check())."""
    f = path or FILE
    try:
        saved = json.loads(f.read_text(encoding="utf-8-sig")) if f.exists() else {}
    except (OSError, ValueError):
        saved = {}
    return _merge(DEFAULT, saved if isinstance(saved, dict) else {})


def rel_ok(rel: str, root: Path | None = None) -> Path | None:
    """A kit file: relative to the repo, inside library/brand or config/brand, existing. None otherwise."""
    root = root or config.ROOT
    rel = str(rel or "").strip().replace("\\", "/")
    if not rel or rel.startswith("/") or re.match(r"^[A-Za-z]:", rel) or ".." in rel.split("/"):
        return None
    p = (root / rel).resolve()
    for d in ASSET_DIRS:
        base = (root / d).resolve()
        if p.is_relative_to(base) and p.is_file():
            return p
    return None


def check(kit: dict, root: Path | None = None) -> list[str]:
    """What is wrong with a kit, in words for the GUI. A file that is named but missing is a problem."""
    errs = []
    for k, v in kit.get("colours", {}).items():
        if not HEX.match(str(v)):
            errs.append(f"colour {k}: {v!r} is not #RRGGBB")
    for role, f in (kit.get("fonts") or {}).items():
        if not FAMILY.match(str(f.get("family", ""))):
            errs.append(f"font {role}: family name {f.get('family')!r} has odd characters")
        if f.get("file") and not str(f["file"]).lower().endswith((".ttf", ".otf")):
            errs.append(f"font {role}: {f['file']} is not a .ttf or .otf file")
        if f.get("file") and not rel_ok(f["file"], root):
            errs.append(f"font {role}: {f['file']} not found in library/brand or config/brand")
    w = kit.get("watermark") or {}
    if w.get("corner") not in CORNERS:
        errs.append(f"watermark corner {w.get('corner')!r}: use {', '.join(CORNERS)}")
    if not 0.05 <= float(w.get("opacity", 0)) <= 1:
        errs.append("watermark opacity: 0.05 to 1")
    if not 0.04 <= float(w.get("size", 0)) <= 0.4:
        errs.append("watermark size: 0.04 to 0.4 of the frame width")
    if w.get("enabled") and not rel_ok(kit.get("logo"), root):
        errs.append("watermark is on but there is no logo (library/brand/logo.png)")
    if kit.get("logo") and not str(kit["logo"]).lower().endswith((".png", ".webp")):
        errs.append("logo: use a PNG (or WebP) with a transparent background")
    for part in ("intro", "outro"):
        c = kit.get(part) or {}
        if c.get("file") and not str(c["file"]).lower().endswith((".mp4", ".mov", ".webm", ".mkv")):
            errs.append(f"{part}: {c['file']} is not a video file")
        if c.get("enabled") and not rel_ok(c.get("file"), root):
            errs.append(f"{part} is on but its file is missing (library/brand/)")
    return errs


def save(kit: dict, path: Path | None = None, kept: Path | None = None, root: Path | None = None) -> Path:
    """Write the kit after check(); the kit it replaces is copied to .zwork/brand-kept/ first."""
    kit = _merge(DEFAULT, kit)
    errs = check(kit, root)
    if errs:
        raise ValueError("; ".join(errs))
    f, kept = path or FILE, kept or KEPT
    if f.exists():
        kept.mkdir(parents=True, exist_ok=True)
        (kept / f"brand-{time.strftime('%Y%m%d-%H%M%S')}.json").write_bytes(f.read_bytes())
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(kit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return f


def scene_look(kit: dict) -> dict | None:
    """Colours and font families for the lesson scene, or None when they are the defaults (nothing to pass)."""
    look = {k: kit["colours"].get(k, DEFAULT["colours"][k]) for k in SCENE_KEYS}
    fonts = {r: (kit.get("fonts", {}).get(r) or {}).get("family", "") for r in ("title", "captions")}
    if look == {k: DEFAULT["colours"][k] for k in SCENE_KEYS} and not any(fonts.values()):
        return None
    return {**look, "fonts": fonts}


def font_file(kit: dict, role: str, root: Path | None = None) -> Path | None:
    return rel_ok((kit.get("fonts", {}).get(role) or {}).get("file"), root)


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


PARTS = ("watermark", "intro", "outro")


def finish_params(kit: dict, root: Path | None = None, use=PARTS) -> dict | None:
    """What the deliver stage adds (watermark, intro, outro) with each file's content hash, for the build cache.
    None when nothing is on, so videos made before the kit stay cached."""
    out = {}
    w = kit.get("watermark") or {}
    logo = rel_ok(kit.get("logo"), root)
    if "watermark" in use and w.get("enabled") and logo:
        out["watermark"] = {"corner": w["corner"], "opacity": float(w["opacity"]), "size": float(w["size"]),
                            "logo": _sha(logo)}
    for part in ("intro", "outro"):
        f = rel_ok((kit.get(part) or {}).get("file"), root)
        if part in use and (kit.get(part) or {}).get("enabled") and f:
            out[part] = _sha(f)
    return out or None


# ----------------------------------------------------------------------------- ffmpeg
def watermark_xy(corner: str, w: int, h: int, logo_w: int) -> tuple[str, str]:
    """Overlay position. Vertical video: the logo sits inside the platform-safe area (below the top 8 %, above
    the bottom 25 %, where the app's own buttons and text go)."""
    m = max(16, int(w * 0.035))
    top = int(h * 0.085) if h > w else m
    bottom = int(h * 0.25) if h > w else m
    x = str(m) if corner.endswith("left") else f"W-w-{m}"
    y = str(top) if corner.startswith("top") else f"H-h-{bottom}"
    return x, y


def _probe(ffmpeg: str, f: Path) -> dict:
    """Width, height, fps and whether there is sound, from ffmpeg's own banner (no ffprobe needed)."""
    r = subprocess.run([ffmpeg, "-hide_banner", "-i", str(f)], capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    t = r.stderr
    m = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", t)
    fps = re.search(r"(\d+(?:\.\d+)?) fps", t)
    return {"w": int(m.group(1)) if m else 0, "h": int(m.group(2)) if m else 0,
            "fps": float(fps.group(1)) if fps else 30.0, "audio": "Audio:" in t}


def apply_command(ffmpeg: str, src: Path, dst: Path, kit: dict, info: dict, parts: dict, video_args: list[str],
                  root: Path | None = None, use=PARTS) -> list[str] | None:
    """The ffmpeg command that adds the watermark, intro and outro to src (info: src's probe; parts: the intro
    and outro probes). None when nothing is on."""
    fp = finish_params(kit, root, use)
    if not fp:
        return None
    W, H, fps = info["w"], info["h"], info["fps"]
    ins, chain, idx = ["-i", str(src)], [], 1
    main_v = "[0:v]"
    if "watermark" in fp:
        wm = kit["watermark"]
        lw = max(2, int(W * float(wm["size"])) // 2 * 2)
        x, y = watermark_xy(wm["corner"], W, H, lw)
        ins += ["-i", str(rel_ok(kit["logo"], root))]
        chain.append(f"[{idx}:v]scale={lw}:-1,format=rgba,colorchannelmixer=aa={float(wm['opacity']):.2f}[wm]")
        chain.append(f"[0:v][wm]overlay={x}:{y}:format=auto[main]")
        main_v, idx = "[main]", idx + 1
    seq = []                                                     # (video label, audio label) in play order
    for part in ("intro", None, "outro"):
        if part is None:
            a = "[0:a]" if info["audio"] else None
            seq.append((main_v, a, None))
            continue
        if part not in fp:
            continue
        f = rel_ok(kit[part]["file"], root)
        ins += ["-i", str(f)]
        p = parts.get(part) or {"audio": False}
        chain.append(f"[{idx}:v]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:"
                     f"color={kit['colours']['background']},fps={fps:g},format=yuv420p,setsar=1[{part}v]")
        seq.append((f"[{part}v]", f"[{idx}:a]" if p.get("audio") else None, part))
        idx += 1
    n = len(seq)
    if n == 1:                                                   # watermark only
        chain.append(f"{main_v}format=yuv420p[v]")
        maps = ["-map", "[v]"] + (["-map", "0:a"] if info["audio"] else [])
        return [ffmpeg, "-y", "-v", "error", *ins, "-filter_complex", ";".join(chain), *maps, *video_args,
                "-c:a", "copy", "-movflags", "+faststart", str(dst)]
    labels = []
    for i, (v, a, part) in enumerate(seq):
        if v == main_v:
            chain.append(f"{main_v}fps={fps:g},format=yuv420p,setsar=1[m{i}v]")
            v = f"[m{i}v]"
        if a is None:                                            # a silent piece still needs a sound track
            secs = (parts.get(part) or {}).get("seconds") if part else info.get("seconds")
            chain.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={float(secs or 1):.3f}[s{i}]")
            a = f"[s{i}]"
        chain.append(f"{a}aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]")
        labels.append(f"{v}[a{i}]")
    chain.append(f"{''.join(labels)}concat=n={n}:v=1:a=1[v][a]")
    return [ffmpeg, "-y", "-v", "error", *ins, "-filter_complex", ";".join(chain), "-map", "[v]", "-map", "[a]",
            *video_args, "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dst)]


def apply(ffmpeg: str, src: Path, dst: Path, kit: dict, video_args: list[str], log=print,
          root: Path | None = None, use=PARTS) -> bool:
    """Write src with the kit's watermark, intro and outro to dst. False (dst untouched) when nothing is on."""
    from . import audio
    info = _probe(ffmpeg, src)
    info["seconds"] = audio.probe_seconds(ffmpeg, src)
    parts = {}
    for part in ("intro", "outro"):
        f = rel_ok((kit.get(part) or {}).get("file"), root)
        if part in use and (kit.get(part) or {}).get("enabled") and f:
            parts[part] = _probe(ffmpeg, f)
            parts[part]["seconds"] = audio.probe_seconds(ffmpeg, f)
    cmd = apply_command(ffmpeg, src, dst, kit, info, parts, video_args, root, use)
    if not cmd:
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.stem + ".brand-tmp" + dst.suffix)
    cmd[-1] = str(tmp)
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"brand kit: ffmpeg failed: {(r.stderr or '').strip()[-400:]}")
    tmp.replace(dst)
    log(f"brand kit: {', '.join(finish_params(kit, root, use))} added")
    return True
