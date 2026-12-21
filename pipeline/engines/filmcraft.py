"""FilmCraft adapter (M5): timeline.json -> editable .fcproj (+ optional FilmCraft export).

FilmCraft (MIT/Apache-2.0, github.com/storytold/filmcraft), driven headless with filmcraft-cli 0.21:
    filmcraft-cli [--project p.fcproj] [--save | --save-as path] exec <command-id> key=value ...
Command ids and parameters were read from this PC's catalog (FILMCRAFT PROBE.bat, 2026-12-07); the ids live in
config/filmcraft-commands.json (COMMANDS below is the same map, used when that file is missing):
    file.newProject {name} · file.newSequence {name,width,height,fps,sampleRate,video,audio}
    file.import {paths:[str]} -> project items · timeline.place {item, track "V1"|"A1", seconds}
    playhead.set + markers.add {target:"program", name} · captions.newTrack / captions.add {text, seconds, durationSeconds}
    export: filmcraft-cli --project p.fcproj export out.mp4 [--preset ...]
Clips are placed by the item ids FilmCraft returns, so the project is built one command at a time; every
step and its answer is written to edit/filmcraft-steps.json. A step that fails is recorded and the build
goes on where it can; the FFmpeg master stays the delivery unless export_with_filmcraft is on.

Layout (stems mode): V1 = render.mp4; A1..A4 = voice, demos, sfx, music stems at 0 s (exact master levels);
a marker per segment; captions on C1 (disabled: they are burned into the render; enable to restyle/export).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from core import config

CANDIDATES = [r"C:\Program Files\ArtCraft\FilmCraft\filmcraft-cli.exe", r"C:\Program Files\FilmCraft\filmcraft-cli.exe",
              os.path.expandvars(r"%LOCALAPPDATA%\Programs\FilmCraft\filmcraft-cli.exe")]


COMMANDS = {"new_project": "file.newProject", "new_sequence": "file.newSequence", "import": "file.import",
            "place": "timeline.place", "playhead": "playhead.set", "marker": "markers.add",
            "caption_track": "captions.newTrack", "caption_add": "captions.add", "caption_set_track": "captions.setTrack"}


def load_commands(path: Path | None = None) -> dict[str, str]:
    """Action -> FilmCraft command id: COMMANDS, overridden by config/filmcraft-commands.json. A broken file
    or an entry without an id is ignored (the built-in id stays), so a typo can't stop the edit stage."""
    path = path or config.ROOT / "config" / "filmcraft-commands.json"
    out = dict(COMMANDS)
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig")).get("commands", {})
    except (OSError, ValueError, AttributeError):
        return out
    for action, entry in data.items():
        cid = entry.get("id") if isinstance(entry, dict) else entry
        if action in out and isinstance(cid, str) and cid.strip():
            out[action] = cid.strip()
    return out


def find_cli(cfg: dict) -> str | None:
    want = cfg.get("engines", {}).get("editor", {}).get("filmcraft", {}).get("cli", "filmcraft-cli")
    for c in [want, *CANDIDATES]:
        p = shutil.which(c) or (c if Path(c).is_file() else None)
        if p:
            return p
    return None


class Cli:
    def __init__(self, exe: str, proj: Path, steps: list):
        self.exe, self.proj, self.steps = exe, proj, steps

    def call(self, args: list[str], label: str, timeout: int = 600) -> dict:
        r = subprocess.run([self.exe, *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout)
        out = r.stdout.strip()
        try:
            data = json.loads(out) if out else None
        except ValueError:
            data = None
            for line in out.splitlines()[::-1]:                     # some commands print several JSON lines
                try:
                    data = json.loads(line)
                    break
                except ValueError:
                    continue
        rec = {"step": label, "args": args, "exit": r.returncode, "result": data if data is not None else out[-2000:],
               "stderr": r.stderr.strip()[-1500:]}
        self.steps.append(rec)
        return rec

    def ex(self, cid: str, label: str | None = None, **params) -> dict:
        kv = [f"{k}={json.dumps(v) if not isinstance(v, str) else v}" for k, v in params.items()]
        return self.call(["--project", str(self.proj), "--save", "exec", cid, *kv], label or cid)


def _ids_for(obj, wanted: dict[str, str], found: dict[str, str]):
    """Walk any JSON answer; an object with an id and a path/name matching one of our files gives its item id."""
    if isinstance(obj, dict):
        ident = obj.get("id") or obj.get("item") or obj.get("itemId")
        ref = " ".join(str(obj.get(k, "")) for k in ("path", "filePath", "mediaPath", "name", "file", "source"))
        if ident:
            for key, fname in wanted.items():
                if key not in found and fname and fname.lower() in ref.lower().replace("\\", "/"):
                    found[key] = ident
        for v in obj.values():
            _ids_for(v, wanted, found)
    elif isinstance(obj, list):
        for v in obj:
            _ids_for(v, wanted, found)


def _new_project(c: Cli, name: str, cid: str = COMMANDS["new_project"]) -> bool:
    for args in (["--save-as", str(c.proj), "exec", cid, f"name={name}"],
                 ["--demo", "--save-as", str(c.proj), "exec", cid, f"name={name}"]):
        c.call(args, "new project")
        if c.proj.exists():
            return True
    return False


def _digest(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def edited(proj: Path) -> bool:
    """The project changed since the pipeline wrote it (or we can't tell): FilmCraft hand edits."""
    mark = proj.with_name(proj.name + ".sha256")
    return not (mark.exists() and mark.read_text(encoding="utf-8").strip() == _digest(proj))


def _scene_project(proj: Path) -> bool:
    from core import editor
    try:
        return editor.is_scene_project(json.loads(proj.read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, StopIteration):
        return False


def set_aside_if_edited(proj: Path, stamp: str | None = None) -> Path | None:
    """Before a rebuild replaces the project: if it changed since the pipeline wrote it (hand edits in
    FilmCraft), or we can't tell, move it to edit/kept/ instead of deleting it. Returns where it went."""
    if not proj.exists():
        return None
    mark = proj.with_name(proj.name + ".sha256")
    if mark.exists() and mark.read_text(encoding="utf-8").strip() == _digest(proj):
        proj.unlink()                                              # untouched pipeline output: safe to replace
        return None
    import time
    kept = proj.parent / "kept" / f"{proj.stem}-{stamp or time.strftime('%Y%m%d-%H%M%S')}{proj.suffix}"
    kept.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(proj), str(kept))
    return kept


def media_files(tl: dict, b: Path, edit: Path) -> tuple[dict[str, Path], dict[str, float]]:
    """({key: file}, {key: seconds}) to import and place. Whole render: "V1" = render.mp4. Scene by scene
    (timeline video entries with a "segment"): "V1:s01".. = content-named copies of each clip in edit/media/, and
    the stems too, so a redo later adds new files instead of changing ones the project already knows."""
    from core import editor
    files: dict[str, Path] = {}
    at: dict[str, float] = {}
    scenes = [v for v in tl.get("video", []) if v.get("segment")]
    if scenes:
        for v in scenes:
            k = f"V1:{v['segment']}"
            files[k] = editor.versioned((b / v["path"]).resolve(), edit / "media", v["segment"]).resolve()
            at[k] = float(v.get("at_s", 0))
        for i, (name, rel) in enumerate(tl["stems"].items(), start=1):
            files[f"A{i}"] = editor.versioned((b / rel).resolve(), edit / "media", name).resolve()
    else:
        files["V1"] = (b / tl["video"][0]["path"]).resolve()
        for i, rel in enumerate(tl["stems"].values(), start=1):
            files[f"A{i}"] = (b / rel).resolve()
    return files, at


def update_edited(exe: str, tl: dict, b: Path, proj: Path, cmds: dict | None = None) -> dict:
    """The owner edited a scene-by-scene project by hand: keep it, and swap in only the clips and stems that
    changed (core/editor.swap). A copy of the project goes to edit/kept/ first."""
    import time
    from core import editor
    cmd = {**COMMANDS, **(cmds or {})}
    steps: list = []
    files, _ = media_files(tl, b, proj.parent)
    want, keyfile = {}, {}
    for k, f in files.items():
        name = k.split(":")[1] if ":" in k else f.stem.rsplit("-", 1)[0]
        want[name], keyfile[name] = f.stem.rsplit("-", 1)[1], f
    data = json.loads(proj.read_text(encoding="utf-8"))
    todo = editor.stale_media(data, want)
    if not todo:
        return {"ok": True, "status": "kept your edits; nothing to swap", "steps": steps, "swapped": []}
    kept = proj.parent / "kept" / f"{proj.stem}-{time.strftime('%Y%m%d-%H%M%S')}{proj.suffix}"
    kept.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(proj, kept)
    c = Cli(exe, proj, steps)
    imp = c.ex(cmd["import"], "import redone", paths=[str(keyfile[k]) for k in todo])
    ids: dict[str, str] = {}
    _ids_for(imp["result"], {k: keyfile[k].name for k in todo}, ids)
    if len(ids) < len(todo):
        ins = c.call(["--project", str(proj), "inspect", "project"], "inspect project")
        _ids_for(ins["result"], {k: keyfile[k].name for k in todo}, ids)
    data = json.loads(proj.read_text(encoding="utf-8"))      # the import added media items: read it again
    durs = {v["segment"]: float(v["dur_s"]) for v in tl.get("video", []) if v.get("segment")}
    done = []
    for k in todo:
        if k not in ids:
            continue
        done.append(editor.swap(data, k, int(ids[k]), durs.get(k, tl.get("duration_s")), is_stem=k not in durs))
    proj.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    ok = len(done) == len(todo)
    return {"ok": ok, "status": ("kept your edits; swapped " if ok else "kept your edits; could not swap all of ")
            + ", ".join(todo), "swapped": done, "steps": steps, "kept_copy": str(kept), "project": str(proj)}


def build_project(exe: str, tl: dict, b: Path, proj: Path, name: str, cmds: dict | None = None) -> dict:
    steps: list = []
    cmd = {**COMMANDS, **(cmds or {})}
    c = Cli(exe, proj, steps)
    proj.parent.mkdir(parents=True, exist_ok=True)
    kept = set_aside_if_edited(proj)
    if not _new_project(c, name, cmd["new_project"]):
        return {"ok": False, "status": "could not create a project (see filmcraft-steps.json)", "steps": steps,
                "kept_previous": str(kept) if kept else None}
    c.ex(cmd["new_sequence"], "new sequence", name=name, width=int(tl.get("width") or 1080), height=int(tl.get("height") or 1920),
         fps=float(tl.get("fps") or 30), sampleRate=48000, video=1, audio=max(1, len(tl["stems"])))
    files, at = media_files(tl, b, proj.parent)
    imp = c.ex(cmd["import"], "import", paths=[str(f) for f in files.values()])
    ids: dict[str, str] = {}
    want = {k: f.name for k, f in files.items()}
    want_full = {k: f.as_posix() for k, f in files.items()}
    _ids_for(imp["result"], want_full, ids)
    _ids_for(imp["result"], want, ids)
    if len(ids) < len(files):                                        # ask the project what it holds
        ins = c.call(["--project", str(proj), "inspect", "project"], "inspect project")
        _ids_for(ins["result"], want, ids)
    placed = []
    for key, f in files.items():
        if key not in ids:
            continue
        track = key.split(":")[0]
        r = c.ex(cmd["place"], f"place {key}", item=ids[key], track=track, seconds=at.get(key, 0))
        if r["exit"] == 0:
            placed.append(key)
    for mk in tl.get("markers", []):
        c.ex(cmd["playhead"], "playhead", seconds=float(mk["at_s"]))
        c.ex(cmd["marker"], f"marker {mk['label']}", target="program", name=mk["label"])
    caps = tl.get("caption_lines") or []
    if caps:
        if c.ex(cmd["caption_track"], "captions", format="Subtitle", name="Captions", language=tl.get("language", "en"))["exit"] == 0:
            for cap in caps:
                c.ex(cmd["caption_add"], "caption", track="C1", text=cap["text"], seconds=cap["start_s"],
                     durationSeconds=round(cap["end_s"] - cap["start_s"], 3))
            c.ex(cmd["caption_set_track"], "captions off", track="C1", enabled=False)
    ok = any(k.split(":")[0] == "V1" for k in placed) and len(placed) == len(files)
    if proj.exists():                                              # lets the next rebuild spot hand edits
        proj.with_name(proj.name + ".sha256").write_text(_digest(proj), encoding="utf-8")
    return {"ok": ok, "status": "project" if ok else f"partial project: placed {placed or 'nothing'} of {list(files)}",
            "project": str(proj), "items": ids, "placed": placed, "steps": steps,
            "kept_previous": str(kept) if kept else None}


def build(cfg: dict, b: Path, log=print, export: bool = False) -> dict:
    tl = json.loads((b / "timeline.json").read_text(encoding="utf-8"))
    ed = b / "edit"
    ed.mkdir(parents=True, exist_ok=True)
    exe = find_cli(cfg)
    if not tl.get("stems"):
        return {"ok": False, "status": "no stems (rebuild assemble)"}
    if not exe:
        return {"ok": False, "status": "filmcraft-cli not found (set engines.editor.filmcraft.cli)"}
    proj = ed / "lesson.fcproj"
    if proj.exists() and edited(proj) and _scene_project(proj) and any(v.get("segment") for v in tl.get("video", [])):
        res = update_edited(exe, tl, b, proj, load_commands())
    else:
        res = build_project(exe, tl, b, proj, tl.get("name") or b.parent.name, load_commands())
    (ed / "filmcraft-steps.json").write_text(json.dumps(res.pop("steps"), indent=1, ensure_ascii=False), encoding="utf-8")
    if export and res["ok"]:
        mp4 = ed / "filmcraft.mp4"
        preset = cfg.get("engines", {}).get("editor", {}).get("filmcraft", {}).get("preset", "Match Source – Adaptive High Bitrate")
        r = subprocess.run([exe, "--project", str(ed / "lesson.fcproj"), "export", str(mp4), "--preset", preset],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3600)
        res.update(export_ok=r.returncode == 0 and mp4.exists(), export=str(mp4), export_log=r.stderr[-800:])
    if res.get("kept_previous"):
        log(f"filmcraft: the previous project had edits; kept it as {res['kept_previous']}")
    log(f"filmcraft: {res['status']}" + (f", export {'ok' if res.get('export_ok') else 'failed'}" if export else ""))
    return res
