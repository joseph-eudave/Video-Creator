"""3D objects for "object" beats: Blender (GPL; what it renders is ours) turns a coin, a block or a free CC0 model
once around, rendered by engines/blender_turntable.py as a transparent PNG sequence. The visuals stage lays it
over the Manim render (visuals/overlays.py), looping it for the length of the segment.

- shape "coin" / "block": built in Blender; an icon (visuals/assets.py) goes on the face.
- model "<words>": the best-matching Poly Haven model (CC0, api.polyhaven.com), downloaded once as glTF into
  library/models/polyhaven/<id>/.
Renders are cached by content hash in library/renders/blender/<hash>/. EEVEE, 720x720, 72 frames (3 s at 24 fps), looped.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

POLYHAVEN = "https://api.polyhaven.com"
SCRIPT = Path(__file__).with_name("blender_turntable.py")
FRAMES, FPS, SIZE = 72, 24, 720


def exe(cfg: dict) -> str | None:
    """blender.exe: engines.visuals.blender.exe, else PATH, else the newest "Blender Foundation" install."""
    from core import config
    bl = cfg.get("engines", {}).get("visuals", {}).get("blender", {})
    if bl.get("enabled") is False:
        return None
    cands = [config.local(bl["exe"]) if bl.get("exe") else None, config.find_tool("blender")]
    base = Path("C:/Program Files/Blender Foundation")
    if base.is_dir():
        cands += sorted(base.glob("Blender */blender.exe"), reverse=True)
    for c in cands:
        if c and Path(c).exists():
            return str(c)
    return None


def find_model(words: str, lib: Path, get) -> dict | None:
    """Best Poly Haven model for the words (name, tags, categories); downloaded as 1k glTF. None if nothing fits."""
    want = set(re.findall(r"[a-z0-9]+", str(words).lower())) - {"a", "an", "the", "of", "3d", "model"}
    if not want:
        return None
    idx_f = lib / "models" / "polyhaven" / "_assets.json"
    if idx_f.exists():
        assets = json.loads(idx_f.read_text(encoding="utf-8"))
    else:
        assets = json.loads(get(f"{POLYHAVEN}/assets?t=models"))
        idx_f.parent.mkdir(parents=True, exist_ok=True)
        idx_f.write_text(json.dumps(assets), encoding="utf-8")
    best, score = None, 0
    for aid, a in assets.items():
        name = set(re.findall(r"[a-z0-9]+", str(a.get("name", "")).lower()))
        tags = set(t.lower() for t in a.get("tags", []) + a.get("categories", []))
        s = 3 * len(want & name) + len(want & tags)
        if s > score:
            best, score = aid, s
    if not best or score < 3:                               # at least one word of the name must match
        return None
    folder = lib / "models" / "polyhaven" / best
    gltf = folder / f"{best}.gltf"
    if not gltf.exists():
        files = json.loads(get(f"{POLYHAVEN}/files/{best}"))
        g = files["gltf"]["1k"]["gltf"]
        folder.mkdir(parents=True, exist_ok=True)
        for rel, inc in (g.get("include") or {}).items():
            p = folder / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(get(inc["url"]))
        gltf.write_bytes(get(g["url"]))
    rec = {"path": str(folder), "licence": "CC0-1.0", "commercial_ok": True, "engine": "polyhaven",
           "source_url": f"https://polyhaven.com/a/{best}", "name": assets[best].get("name")}
    (folder / "licence.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    return {"id": best, "gltf": str(gltf), "record": rec}


def spec_for(beat: dict, icon_svg: str | None, model_gltf: str | None) -> dict:
    return {"shape": None if model_gltf else (beat.get("shape") if beat.get("shape") in ("coin", "block") else "coin"),
            "icon_svg": icon_svg, "model": model_gltf, "frames": FRAMES, "fps": FPS, "size": SIZE, "samples": 16}


def key(spec: dict) -> str:
    raw = dict(spec)
    for k in ("icon_svg", "model"):
        if raw.get(k) and Path(raw[k]).exists():
            raw[k] = hashlib.sha256(Path(raw[k]).read_bytes()).hexdigest()[:16]
    raw["script"] = hashlib.sha256(SCRIPT.read_bytes()).hexdigest()[:12]
    return hashlib.sha256(json.dumps(raw, sort_keys=True).encode()).hexdigest()[:16]


def command(blender: str, spec_file: Path, out: Path) -> list[str]:
    return [blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(SCRIPT), "--",
            "--spec", str(spec_file), "--out", str(out)]


def render(cfg: dict, beat: dict, lib: Path, icon_svg: str | None, get, lock=None, log=print) -> dict | None:
    """{"frames": pattern, "fps", "w", "h", "record", "loop": True} or None (no Blender, no model, render failed)."""
    blender = exe(cfg)
    if not blender:
        return None
    model, records = None, []
    if beat.get("model") and beat.get("shape") not in ("coin", "block"):
        try:
            model = find_model(beat["model"], lib, get)
        except Exception as e:                                # noqa: BLE001 - offline
            log(f"blender: model search failed ({e})")
        if not model:
            log(f"blender: no CC0 model for {beat['model']!r}; showing the icon or text instead")
            return None
        records.append(model["record"])
    spec = spec_for(beat, icon_svg, model and model["gltf"])
    out = lib / "renders" / "blender" / key(spec)
    if not (out / f"f_{FRAMES:04d}.png").exists():
        tmp = out.with_name(out.name + ".tmp")
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        (tmp / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
        log(f"blender: rendering {spec['shape'] or 'model ' + model['id']} turntable ({FRAMES} frames)")
        try:
            from contextlib import nullcontext
            with (lock() if lock else nullcontext()):
                r = subprocess.run(command(blender, tmp / "spec.json", tmp), capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=1800)
        except (subprocess.SubprocessError, OSError) as e:
            log(f"blender: failed ({e})")
            return None
        if r.returncode or not (tmp / f"f_{FRAMES:04d}.png").exists():
            tail = "\n".join((r.stdout + r.stderr).strip().splitlines()[-6:])
            log(f"blender: render failed (exit {r.returncode}):\n{tail}")
            return None
        shutil.rmtree(out, ignore_errors=True)
        tmp.rename(out)
    records.append({"path": str(out), "licence": "own-render", "commercial_ok": True, "engine": "blender",
                    "source_url": "https://www.blender.org/about/license/",
                    "note": "rendered by Blender (GPL tool; output is ours) from our own scene script"})
    return {"frames": str(out / "f_%04d.png"), "fps": FPS, "w": SIZE, "h": SIZE, "records": records, "loop": True,
            "start_number": 1}
