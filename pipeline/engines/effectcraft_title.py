"""Kinetic titles with EffectCraft (MIT OR Apache-2.0; installed with ArtCraft): a "title" beat becomes a short
transparent PNG sequence that the visuals stage lays over the Manim render (visuals/overlays.py).

Recipe tested 2026-12-12 with effectcraft-cli 0.23.0: comp.new -> layer.newText (paragraph box) ->
layer.applyTextPreset, saved as .ecproj, rendered with --format png --channels rgba. A 3 s title renders in
under a second. Frames are cached by content hash in library/renders/effectcraft/<hash>/.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

PRESETS = ["bounceInWords", "fadeUpCharacters", "trackingIn", "blurIn", "dropInLines", "typewriter", "scramble", "jitter"]
W, H, FPS = 1000, 640, 30                     # the clip is scaled to the beat area when it is laid over the render


def exe(cfg: dict) -> str | None:
    """effectcraft-cli: engines.visuals.effectcraft.cli, else PATH, else the default install folder."""
    from core import config
    ec = cfg.get("engines", {}).get("visuals", {}).get("effectcraft", {})
    if ec.get("enabled") is False:
        return None
    for c in (config.local(ec["cli"]) if ec.get("cli") else None, config.find_tool("effectcraft-cli"),
              Path("C:/Program Files/EffectCraft/effectcraft-cli.exe")):
        if c and Path(c).exists():
            return str(c)
    return None


def steps(text: str, preset: str, seconds: float, accent: str = "#FF9F1C", ink: str = "#F4F1EA") -> list[dict]:
    words = str(text).split()
    size = 120 if len(words) <= 3 else 104 if len(words) <= 6 else 88
    return [{"command": "comp.new", "params": {"name": "Title", "width": W, "height": H, "frameRate": FPS,
                                               "duration": round(max(1.0, seconds), 2), "background": "#0F1726",
                                               "open": True}},
            {"command": "layer.newText", "params": {"text": str(text), "box": [30, 60, W - 60, H - 120], "size": size,
                                                    "fill": ink, "justify": "center", "fauxBold": True,
                                                    "stroke": accent, "strokeWidth": 0}},
            {"command": "layer.applyTextPreset", "params": {"preset": preset if preset in PRESETS else PRESETS[0]}}]


def key(text: str, preset: str, seconds: float) -> str:
    raw = json.dumps(steps(text, preset, seconds), sort_keys=True) + "|v1"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def render(cfg: dict, text: str, seconds: float, lib: Path, preset: str = "bounceInWords", log=print) -> dict | None:
    """{"frames": "<dir>/f_%05d.png", "fps", "w", "h", "record"} or None when EffectCraft is missing or fails."""
    cli = exe(cfg)
    if not cli:
        return None
    seconds = round(min(max(1.0, seconds), 8.0), 2)       # the title animates in, then holds; longer adds nothing
    out = lib / "renders" / "effectcraft" / key(text, preset, seconds)
    pattern = out / "f_%05d.png"
    if not (out / "f_00000.png").exists():
        tmp = out.with_name(out.name + ".tmp")
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        (tmp / "steps.json").write_text(json.dumps(steps(text, preset, seconds), ensure_ascii=False), encoding="utf-8")
        try:
            subprocess.run([cli, "--empty", "run", "--commands", str(tmp / "steps.json"), "--save-as", str(tmp / "title.ecproj")],
                           check=True, capture_output=True, timeout=120)
            subprocess.run([cli, "--project", str(tmp / "title.ecproj"), "render", "--comp", "Title", "--out",
                            str(tmp / "f.png"), "--format", "png", "--channels", "rgba"],
                           check=True, capture_output=True, timeout=600)
        except (subprocess.SubprocessError, OSError) as e:
            log(f"effectcraft: title failed ({e}); the scene shows it as text")
            return None
        if not (tmp / "f_00000.png").exists():
            log("effectcraft: no frames written; the scene shows the title as text")
            return None
        shutil.rmtree(out, ignore_errors=True)
        tmp.rename(out)
    rec = {"path": str(out), "licence": "MIT OR Apache-2.0", "commercial_ok": True, "engine": "effectcraft",
           "source_url": "local install: C:/Program Files/EffectCraft/NOTICE",
           "note": "kinetic title rendered from our own EffectCraft project; text in the bundled Inter font (OFL-1.1)"}
    return {"frames": str(pattern), "fps": FPS, "w": W, "h": H, "record": rec, "loop": False}
