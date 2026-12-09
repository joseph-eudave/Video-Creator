"""Stage commands. Each builder returns a plan; nothing here raises for a
missing tool — a plan with available=False is a valid answer."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent / "tools"

TIER_DEFAULT = "T0"


def load_manifest() -> list[dict]:
    data = json.loads((Path(__file__).resolve().parent / "stages.json").read_text(encoding="utf-8-sig"))
    return data["stages"]


def load_tier(tier: str) -> dict:
    cfg = json.loads((Path(__file__).resolve().parent / "config" / "tiers.json").read_text(encoding="utf-8-sig"))
    tiers = cfg["tiers"]
    return tiers.get(tier, tiers[TIER_DEFAULT])


def _out(project: Path, rel: str) -> Path:
    return project / rel


def _exists_all(project: Path, rels: list[str]) -> bool:
    return all(_out(project, r).exists() for r in rels)


def _segments(project: Path) -> list[dict]:
    path = project / "script.json"
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("segments", [])
    except json.JSONDecodeError:
        return []


def _prompt(project: Path) -> str:
    topic = project / "topic.md"
    body = topic.read_text(encoding="utf-8") if topic.exists() else ""
    cfg = project / "project.json"
    style = ""
    if cfg.exists():
        style = json.dumps(json.loads(cfg.read_text(encoding="utf-8")), ensure_ascii=False)
    return (
        "You write video scripts as JSON only, no prose. Schema: "
        '{"version":"1.0","project":str,"title":str,"audience":str,"objectives":[str],'
        '"segments":[{"id":str,"kind":"intro|teach|demo|recap|outro","narration":str,'
        '"on_screen":[str],"broll":[str],"duration_s":int}],"cues":[{"at_s":num,"type":str,"text":str}]}\n'
        f"Project config: {style}\nTopic:\n{body}\n"
        "Return 6-12 segments; every demo segment must name the software on screen."
    )


def plan(stage: dict, project: Path, cfg: dict, snap: dict, tier: str) -> dict:
    """Build the command for one stage. Pure: no execution, no side effects."""
    name = stage["name"]
    mode = stage.get("mode", "cli")
    base = {"stage": name, "slot": stage.get("slot"), "mode": mode,
            "available": True, "argv": [], "stdin": None,
            "note": "", "outputs": stage.get("outputs", [])}

    def need(binary: str):
        ok = snap["binaries"].get(binary, {}).get("present", False)
        if not ok:
            base["available"] = False
            base["note"] = f"missing tool: {binary}"

    if name == "script":
        need("ollama")
        base["argv"] = ["ollama", "run", cfg["llm"], "--format", "json"]
        base["stdin"] = _prompt(project)
        base["capture_stdout_to"] = "script.json"

    elif name == "voice":
        need("piper")
        segs = _segments(project)
        model = os.environ.get("VP_VOICE_MODEL", str(project / "models" / "voice.onnx"))
        base["argv"] = ["piper", "--model", model, "--output_file", "voice/segment.wav"]
        base["segment_count"] = len(segs)
        base["note"] = f"{len(segs)} segments; executed once per segment into voice/sNN.wav"

    elif name == "music":
        base["note"] = ("Produce or export music/bed.wav (48 kHz/24-bit) in FL Studio, "
                        "or run the ACE-Step worker. Satisfied when the file exists.")

    elif name == "analysis":
        need("ffmpeg")
        base["argv"] = [sys.executable, str(TOOLS / "features.py"),
                        "music/bed.wav", "analysis/features.json"]

    elif name == "visuals":
        need("blender")
        base["argv"] = ["blender", "-b", "-P", str(TOOLS / "plates.py"), "--",
                        "script.json", "analysis/features.json", "visuals"]
        base["note"] = "Blender plates; needs tools/plates.py to exist in this install"

    elif name == "capture":
        base["note"] = ("Record with OBS (websocket on :4455), mark steps with the Stream Deck hotkey; "
                        "satisfied when capture/markers.json exists")

    elif name == "edit":
        base["argv"] = [sys.executable, "-c",
                        "import sys;print('assemble in Resolve Studio; export edit/roughcut.mov')"]
        base["note"] = "Resolve scripting or manual assembly; satisfied when edit/roughcut.mov exists"

    elif name == "captions":
        need("whisperx")
        base["argv"] = ["whisperx", "mix/master.wav", "--output_format", "srt",
                        "--output_dir", "captions"]

    elif name == "mix":
        need("ffmpeg")
        chain = (
            "[0:a]highpass=f=80,equalizer=f=250:t=q:w=1:g=-3,"
            "equalizer=f=3400:t=q:w=1.2:g=2.5,"
            "acompressor=threshold=0.08:ratio=3:attack=6:release=140:makeup=3[voice];"
            "[1:a]volume=0.22[bed];[voice][bed]amix=inputs=2:duration=longest:dropout_transition=0,"
            "alimiter=limit=0.891,loudnorm=I=-14:TP=-1:LRA=11[out]"
        )
        base["argv"] = ["ffmpeg", "-y", "-i", "voice/full.wav", "-i", "music/bed.wav",
                        "-filter_complex", chain, "-map", "[out]",
                        "-ar", "48000", "-c:a", "pcm_s24le", "mix/master.wav"]

    elif name == "deliver":
        need("ffmpeg")
        vcodec = "h264_nvenc" if cfg.get("encode", "").startswith("h264_nvenc") else "libx264"
        base["argv"] = ["ffmpeg", "-y", "-i", "edit/roughcut.mov", "-i", "mix/master.wav",
                        "-map", "0:v", "-map", "1:a", "-c:v", vcodec, "-b:v", "12M",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "384k",
                        "-ar", "48000", "-movflags", "+faststart",
                        "deliver/yt-16x9.mp4"]

    elif name == "archive":
        base["note"] = "native: hashes outputs, re-runs the licence gate, writes archive/index.json"

    return base


def execute(stage: dict, plan_d: dict, project: Path) -> dict:
    """Run one planned stage. Returns a structured result, never raises."""
    name = stage["name"]
    mode = plan_d["mode"]

    if mode == "checkpoint" or mode == "native":
        if mode == "native" and name == "archive":
            return _archive(project)
        if _exists_all(project, stage.get("outputs", [])):
            return {"stage": name, "ok": True, "satisfied": True}
        return {"stage": name, "ok": True, "stopped": True,
                "instruction": plan_d.get("note") or "human step required"}

    if not plan_d.get("available"):
        return {"stage": name, "ok": False, "missing": plan_d.get("note")}

    # a stage owns its output directories; ffmpeg will not create them
    for rel in stage.get("outputs", []):
        (project / rel).parent.mkdir(parents=True, exist_ok=True)

    if name == "voice":
        return _voice(project, plan_d)

    argv = plan_d["argv"]
    stdin = plan_d.get("stdin")
    try:
        proc = subprocess.run(argv, cwd=str(project), input=stdin,
                              capture_output=True, text=True, timeout=3600)
    except FileNotFoundError:
        return {"stage": name, "ok": False, "missing": argv[0]}
    except subprocess.TimeoutExpired:
        return {"stage": name, "ok": False, "timeout": True}

    if proc.returncode != 0:
        return {"stage": name, "ok": False, "exit": proc.returncode,
                "stderr": (proc.stderr or "")[-800:]}

    target = plan_d.get("capture_stdout_to")
    if target:
        dest = project / target
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(proc.stdout, encoding="utf-8")

    return {"stage": name, "ok": True, "exit": 0}


def _voice(project: Path, plan_d: dict) -> dict:
    import shutil
    segs = _segments(project)
    if not segs:
        return {"stage": "voice", "ok": False, "error": "script.json has no segments"}
    out_dir = project / "voice"
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {"version": "1.0", "engine": "piper", "segments": []}
    for seg in segs:
        dest = out_dir / f"{seg['id']}.wav"
        argv = list(plan_d["argv"])
        argv[argv.index("voice/segment.wav")] = str(dest.relative_to(project))
        try:
            proc = subprocess.run(argv, cwd=str(project), input=seg.get("narration", ""),
                                  capture_output=True, text=True, timeout=600)
        except FileNotFoundError:
            return {"stage": "voice", "ok": False, "missing": "piper"}
        if proc.returncode != 0 or not dest.exists():
            return {"stage": "voice", "ok": False, "exit": proc.returncode, "at": seg["id"]}
        manifest["segments"].append({"id": seg["id"], "path": str(dest.relative_to(project))})
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return {"stage": "voice", "ok": True, "segments": len(manifest["segments"])}


def _archive(project: Path) -> dict:
    import hashlib
    index = {"version": "1.0", "outputs": [], "licence": None}
    deliver = project / "deliver" / "manifest.json"
    if deliver.exists():
        data = json.loads(deliver.read_text(encoding="utf-8"))
        for item in data.get("outputs", []):
            path = project / item["path"]
            if path.exists():
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                index["outputs"].append({"path": item["path"], "sha256": digest,
                                         "platform": item.get("platform")})
    import licence
    index["licence"] = licence.check(str(project))
    dest = project / "archive" / "index.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(index, indent=2), encoding="utf-8")
    return {"stage": "archive", "ok": index["licence"]["fail"] == 0,
            "outputs": len(index["outputs"]), "licence_fail": index["licence"]["fail"]}
