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


# Words that describe an object rather than name it: a match on these alone picked "Vintage Binoculars" for
# "vintage microphone diaphragm close up" (2026-12-15). The name must share a word outside this set.
DESCRIBERS = {"vintage", "old", "new", "modern", "antique", "retro", "classic", "small", "big", "large", "tiny",
              "close", "up", "closeup", "detailed", "simple", "wooden", "wood", "metal", "metallic", "plastic", "glass",
              "black", "white", "red", "blue", "green", "yellow", "brown", "grey", "gray", "silver", "gold", "golden",
              "shiny", "rusty", "broken", "round", "square", "low", "high", "poly", "view", "shot", "cutaway", "inside"}


OBJECTS = Path(__file__).resolve().parents[2] / "tools" / "vc3d" / "examples"


def find_object(words: str, root: Path | None = None) -> dict | None:
    """Our own measured Sand3D model (tools/vc3d) when the words name it: its GLB, only if its verify report passed.
    Every naming word must belong to the object, so "condenser microphone" never gets the dynamic one."""
    want = set(re.findall(r"[a-z0-9]+", str(words).lower())) - DESCRIBERS - {"a", "an", "the", "of", "3d", "model"}
    for sheet in sorted((root or OBJECTS).glob("*/refsheet.json")):
        d = sheet.parent
        title = json.loads(sheet.read_text(encoding="utf-8")).get("title", "").split("(")[0]
        name = re.findall(r"[a-z0-9]+", title.lower())
        nouns = {name[-1], d.name.split("_")[-1]} if name else set()
        if not want & nouns or want - set(name) - set(d.name.split("_")):
            continue
        glb, rep = d / "out" / f"{d.name}.glb", d / "out" / "verify" / "report.json"
        if glb.is_file() and rep.is_file() and json.loads(rep.read_text(encoding="utf-8")).get("pass") is True:
            return {"id": d.name, "gltf": str(glb), "record": {
                "path": str(glb), "licence": "original (modelled in code)", "commercial_ok": True, "engine": "sand3d",
                "source_url": f"tools/vc3d/examples/{d.name}/refsheet.json", "name": title.strip()}}
    return None


def made_model(want: set, lib: Path) -> dict | None:
    """A model generated on this PC and kept by name: library/models/own/<name>/model.glb + licence.json, when every
    word names it ("human ear" -> human_ear)."""
    for lic in sorted((lib / "models" / "own").glob("*/licence.json")):
        d = lic.parent
        if want - DESCRIBERS and want <= set(d.name.split("_")) | DESCRIBERS and (d / "model.glb").is_file():
            rec = json.loads(lic.read_text(encoding="utf-8"))
            if rec.get("commercial_ok") is True:
                return {"id": d.name, "gltf": str(d / "model.glb"), "record": {**rec, "path": str(d)}}
    return None


def find_model(words: str, lib: Path, get) -> dict | None:
    """Our own checked object (find_object) first, else the best Poly Haven model for the words (name, tags, categories); downloaded as 1k glTF. None if nothing fits:
    the model's name must share a word that names the object, not only a describing word (DESCRIBERS)."""
    want = set(re.findall(r"[a-z0-9]+", str(words).lower())) - {"a", "an", "the", "of", "3d", "model"}
    if not want:
        return None
    own = find_object(words) or made_model(want, lib)
    if own:
        return own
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
        if not (want & name) - DESCRIBERS:
            continue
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


HDRI_RES = "1k"                                              # lighting only (the background stays transparent)
TURNTABLE_HDRI = "studio_small_09"                          # Poly Haven, CC0: soft studio light for turntables


def find_hdri(hdri_id: str, lib: Path, get) -> dict | None:
    """A Poly Haven HDRI (CC0) as a 1k .hdr in library/hdri/polyhaven/<id>/, checked against the API's md5.
    {"id", "hdr", "record"}, or None when the id is unknown or the download is broken."""
    import hashlib as _h
    if not re.fullmatch(r"[a-z0-9_]+", str(hdri_id or "")):
        return None
    folder = lib / "hdri" / "polyhaven" / hdri_id
    hdr = folder / f"{hdri_id}_{HDRI_RES}.hdr"
    if not hdr.exists():
        files = json.loads(get(f"{POLYHAVEN}/files/{hdri_id}"))
        f = (files.get("hdri") or {}).get(HDRI_RES, {}).get("hdr")
        if not f:
            return None
        data = get(f["url"])
        if f.get("md5") and _h.md5(data).hexdigest() != f["md5"]:
            raise ValueError(f"HDRI {hdri_id}: download does not match its md5")
        folder.mkdir(parents=True, exist_ok=True)
        hdr.write_bytes(data)
    rec = {"path": str(folder), "licence": "CC0-1.0", "commercial_ok": True, "engine": "polyhaven",
           "source_url": f"https://polyhaven.com/a/{hdri_id}", "name": hdri_id, "use": "lighting (HDRI)"}
    (folder / "licence.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    return {"id": hdri_id, "hdr": str(hdr), "record": rec}


def spec_for(beat: dict, icon_svg: str | None, model_gltf: str | None, hdri: str | None = None) -> dict:
    return {"shape": None if model_gltf else (beat.get("shape") if beat.get("shape") in ("coin", "block") else "coin"),
            "icon_svg": icon_svg, "model": model_gltf, "frames": FRAMES, "fps": FPS, "size": SIZE, "samples": 16,
            "hdri": hdri}


def key(spec: dict) -> str:
    raw = dict(spec)
    for k in ("icon_svg", "model", "hdri"):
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
    hdri = None
    try:
        hdri = find_hdri(TURNTABLE_HDRI, lib, get)
    except Exception as e:                                    # noqa: BLE001 - offline: the area lights alone
        log(f"blender: studio HDRI skipped ({e})")
    if hdri:
        records.append(hdri["record"])
    spec = spec_for(beat, icon_svg, model and model["gltf"], hdri and hdri["hdr"])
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
