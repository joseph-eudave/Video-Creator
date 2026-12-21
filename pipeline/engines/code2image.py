"""Illustration beats drawn in code by Code2Image Master (github.com/Correr-Zhou/code2image-master, Apache-2.0).

Code2Image is an agent skill, not a model: Claude Code (or Codex) writes SVG/canvas/Python drawing code, renders
it and has a reviewer subagent judge it. The brain never gets tools (CLAUDE.md), so the build does not draw.
Instead:

  1. `vc code2image todo <topic>` lists the illustration beats that have no drawing yet and writes a job file
     (`.zwork/code2image/<topic>/jobs.json` + `JOBS.md`) with the prompt, size, house style and output path.
  2. An agent session with the skill draws each one (step card: pipeline/visuals/CODE2IMAGE_STEP_CARD.md).
  3. `vc code2image add <topic> --job K --png file.png [--source dir]` stores it in
     library/images/code2image/<key>.png with a .licence.json sidecar (original artwork, no AI model).
  4. The next build's visuals stage uses it for that beat (engines.images.source: auto or code2image).

The key is the cleaned prompt plus the house style, so a changed prompt never reuses an old drawing.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

from engines.comfy_images import STYLE, clean

SKILL_URL = "https://github.com/Correr-Zhou/code2image-master"
SOURCES = ("auto", "code2image", "comfyui", "off")
SIZE = [1080, 1080]


def settings(cfg: dict) -> dict:
    im = (cfg or {}).get("engines", {}).get("images", {})
    c = im.get("code2image") or {}
    src = im.get("source") or "auto"
    return {"source": src if src in SOURCES else "auto",
            "skill": c.get("skill") or "~/.claude/skills/code2image-master",
            "size": list(c.get("size") or SIZE), "style": c.get("style") or im.get("style") or STYLE}


def folder(lib: Path) -> Path:
    return Path(lib) / "images" / "code2image"


def key(s: dict, prompt: str) -> str:
    return hashlib.sha1(json.dumps({"prompt": clean(prompt), "style": s["style"]}, sort_keys=True)
                        .encode("utf-8")).hexdigest()[:16]


def find(cfg: dict, lib: Path, prompt) -> dict | None:
    """{"path", "record"} of the stored drawing for this prompt, or None."""
    s = settings(cfg)
    p = clean(prompt)
    if not p:
        return None
    out = folder(lib) / f"{key(s, p)}.png"
    side = Path(str(out) + ".licence.json")
    if out.is_file() and side.is_file():
        return {"path": str(out), "record": json.loads(side.read_text(encoding="utf-8"))}
    return None


def jobs(cfg: dict, lib: Path, script: dict) -> list[dict]:
    """Illustration beats of one script that still need a drawing."""
    from engines import comfy_images
    s = settings(cfg)
    out = []
    for p in comfy_images.wanted(script):
        if find(cfg, lib, p) is None:
            k = key(s, p)
            out.append({"key": k, "prompt": p, "size": s["size"], "style": s["style"],
                        "out": str(folder(lib) / f"{k}.png")})
    return out


def write_jobs(cfg: dict, lib: Path, scripts: list[dict], dest: Path) -> list[dict]:
    """jobs.json + JOBS.md for an agent with the skill. Returns the jobs (one per prompt)."""
    seen, todo = set(), []
    for sc in scripts:
        for j in jobs(cfg, lib, sc):
            if j["key"] not in seen:
                seen.add(j["key"])
                todo.append(j)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "jobs.json").write_text(json.dumps(todo, indent=1, ensure_ascii=False), encoding="utf-8")
    lines = ["# Code2Image drawings to make", "",
             "Follow pipeline/visuals/CODE2IMAGE_STEP_CARD.md. One PNG per job, at the size given, then",
             "`vc code2image add <topic> --job <key> --png <file> --source <folder with the drawing code>`.", ""]
    for j in todo:
        lines += [f"## {j['key']}", f"- prompt: {j['prompt']}", f"- size: {j['size'][0]}x{j['size'][1]} px",
                  f"- house style: {j['style']}", "- no words or letters in the picture, no real people or brands", ""]
    (dest / "JOBS.md").write_text("\n".join(lines), encoding="utf-8")
    return todo


def png_size(path: Path) -> tuple[int, int]:
    b = Path(path).read_bytes()[:24]
    if b[:8] != b"\x89PNG\r\n\x1a\n" or b[12:16] != b"IHDR":
        raise ValueError(f"{path} is not a PNG")
    return struct.unpack(">II", b[16:24])


def add(cfg: dict, lib: Path, prompt, png: Path, source: Path | None = None, tool: str = "code2image-master") -> dict:
    """Store a finished drawing for `prompt`. Keeps the drawing code next to it when `source` is given."""
    s = settings(cfg)
    p = clean(prompt)
    if not p:
        raise ValueError("empty prompt")
    w, h = png_size(png)
    if min(w, h) < 512:
        raise ValueError(f"{png} is {w}x{h}; draw it at {s['size'][0]}x{s['size'][1]}")
    k = key(s, p)
    out = folder(lib) / f"{k}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(png, out)
    if source and Path(source).is_dir():
        dst = folder(lib) / "source" / k
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(source, dst, ignore=shutil.ignore_patterns("node_modules", "*.png", "*.jpg"))
    rec = {"path": str(out), "licence": "original (drawn in code)", "source_url": SKILL_URL,
           "commercial_ok": True, "engine": tool, "tool_licence": "Apache-2.0",
           "use": "scene illustration (drawn in code)", "prompt": p, "ai_generated": False, "size": [w, h]}
    Path(str(out) + ".licence.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")
    return {"path": str(out), "record": rec}


def skill_ready(cfg: dict) -> tuple[bool, str]:
    """For vc health / the GUI: is the skill installed on this PC, and is Node there to run it?"""
    d = Path(settings(cfg)["skill"]).expanduser()
    if not (d / "SKILL.md").is_file():
        return False, f"skill not installed ({d}); see {SKILL_URL}"
    if shutil.which("node") is None:
        return False, "Node.js 22+ is not on PATH"
    return True, str(d)
