"""Scene pictures drawn by a local image model through ComfyUI: the "illustration" beat, and `vc image`.

An illustration is for an idea that has no real photo (a metaphor, a process, an imagined scene); real people,
places and objects stay on the image beat (Wikimedia Commons photos) or icons. The model and its workflow are
the thumbnails' (engines.thumbnails: comfyui_url, workflows, workflow_values) so one ComfyUI set-up serves both;
engines.images picks the engine, size and the channel's picture style:

  "images": {"enabled": true, "engine": null,          null = engines.thumbnails.engine
             "size": [1024, 1024], "style": "...", "negative": "...", "steps"/"cfg": optional overrides}

Same licence gate as thumbnails (engines/comfyui.py LICENCES; a generic checkpoint needs its licence in
workflow_values). Pictures are cached by everything that shapes them in library/images/generated/<key>.png with
a .licence.json sidecar, so a rebuild never redraws them and a different prompt never reuses one.
Without ComfyUI, the workflow file or an allowed licence, generate() returns None and the beat shows its icon
or label instead; it never fails the build.

Paid engines (Ideogram 4.6, a Comfy.org partner node billed in Comfy credits per picture): the ComfyUI account
API key comes from the environment variable named by engines.images.api_key_env (default COMFY_ORG_API_KEY;
never from config files in git). At most engines.images.max_paid_per_run new pictures are bought per run
(default 3); cached pictures cost nothing again.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from contextlib import nullcontext
from pathlib import Path

from core import config
from engines import comfyui

STYLE = ("clean flat educational illustration, one clear subject, simple shapes, soft light, deep navy background "
         "#0F1726, amber and teal accents")
NEGATIVE = "text, letters, words, watermark, logo, signature, blurry, photo of a real person, extra fingers"
MAX_PROMPT = 400
PAID = {"bought": 0}                                    # new paid pictures this run (process)
IDEOGRAM_46_SIZES = [(1024, 1024), (896, 1120), (1120, 896), (864, 1152), (1152, 864), (832, 1248), (1248, 832),
                     (800, 1280), (1280, 800)]          # its 1K sizes (comfy_api_nodes/nodes_ideogram.py)


def settings(cfg: dict) -> dict:
    """engines.images over the thumbnails' ComfyUI set-up (url, workflows, workflow_values)."""
    th = cfg.get("engines", {}).get("thumbnails", {})
    im = cfg.get("engines", {}).get("images", {})
    return {"enabled": bool(im.get("enabled", True)),
            "engine": im.get("engine") or th.get("engine") or "ming-image-0.2",
            "comfyui_url": im.get("comfyui_url") or th.get("comfyui_url") or "http://127.0.0.1:8188",
            "workflows": {**(th.get("workflows") or {}), **(im.get("workflows") or {})},
            "workflow_values": {**(th.get("workflow_values") or {}), **(im.get("workflow_values") or {})},
            "size": list(im.get("size") or [1024, 1024]), "style": im.get("style") or STYLE,
            "negative": im.get("negative") or NEGATIVE, "quality": im.get("quality") or "low",
            "api_key_env": im.get("api_key_env") or "COMFY_ORG_API_KEY",
            "max_paid_per_run": int(im.get("max_paid_per_run", 3))}


def paid(s: dict) -> bool:
    return bool(comfyui.LICENCES.get(s["engine"], {}).get("paid"))


def ideogram_size(w: int, h: int) -> str:
    """Ideogram 4.6's 1K size closest in shape to w x h, as its node names it."""
    bw, bh = min(IDEOGRAM_46_SIZES, key=lambda x: abs(x[0] / x[1] - w / h))
    from math import gcd
    g = gcd(bw, bh)
    return f"(1K) {bw}x{bh} ({bw // g}:{bh // g})"


def clean(prompt) -> str:
    """One line, no markers a workflow could read as its own ({{...}}), at most MAX_PROMPT characters."""
    p = " ".join(str(prompt or "").replace("{{", "(").replace("}}", ")").split())
    return p[:MAX_PROMPT]


def values(s: dict, prompt: str) -> dict:
    """What the workflow's markers get. The seed comes from the prompt, so a rebuild draws the same picture."""
    w, h = (int(x) for x in s["size"])
    w, h = max(256, -(-w // 16) * 16), max(256, -(-h // 16) * 16)          # models want multiples of 16
    extra = {k: v for k, v in (s["workflow_values"].get(s["engine"]) or {}).items()
             if k not in ("licence", "source_url") and not k.startswith("_")}
    seed = int(hashlib.sha1(prompt.encode("utf-8")).hexdigest()[:8], 16) % 2147483647     # nodes take int32
    v = {"prompt": f"{prompt}. {s['style']}", "negative": s["negative"], "width": w, "height": h, "seed": seed, **extra}
    if s["engine"].startswith("ideogram"):              # no negative input: say it in the prompt
        v.update(prompt=f"{prompt}. {s['style']}. No text, no letters, no logos.", size=ideogram_size(w, h),
                 quality=s["quality"])
    return v


def workflow_file(s: dict) -> Path | None:
    rel = s["workflows"].get(s["engine"])
    if not rel:
        return None
    p = Path(rel)
    return p if p.is_absolute() else config.ROOT / p


def key(s: dict, prompt: str, wf: Path | None) -> str:
    h = hashlib.sha1()
    h.update(json.dumps({"engine": s["engine"], "values": values(s, prompt)}, sort_keys=True).encode("utf-8"))
    if wf is not None and wf.is_file():
        h.update(wf.read_bytes())
    return h.hexdigest()[:16]


def record(s: dict, path: Path, prompt: str) -> dict:
    info = comfyui.licence_info(s["engine"], s)
    return {"path": str(path), "licence": info.get("licence") or "unknown", "source_url": info.get("source_url"),
            "commercial_ok": True, "engine": s["engine"], "use": "scene illustration (generated)",
            "prompt": prompt, "ai_generated": True, **({"paid": True} if paid(s) else {})}


def generate(cfg: dict, prompt, lib: Path, lock=None, log=print) -> dict | None:
    """{"path", "record"} for a picture of `prompt`, or None (logged) when it can't be drawn here."""
    s = settings(cfg)
    prompt = clean(prompt)
    if not prompt:
        return None
    if not s["enabled"]:
        log("images: engines.images.enabled is false")
        return None
    ok, lic = comfyui.licence_ok(s["engine"], s)
    if not ok:
        log(f"images: {s['engine']} ({lic}) is blocked by the licence gate")
        return None
    wf = workflow_file(s)
    out = lib / "images" / "generated" / f"{key(s, prompt, wf)}.png"
    side = Path(str(out) + ".licence.json")
    if out.is_file() and side.is_file():
        return {"path": str(out), "record": json.loads(side.read_text(encoding="utf-8"))}
    if wf is None or not wf.is_file():
        log(f"images: no workflow for {s['engine']} (see config/comfy/README.txt)")
        return None
    extra = None
    if paid(s):
        api_key = os.environ.get(s["api_key_env"], "").strip()
        if not api_key:
            log(f"images: {s['engine']} is a paid Comfy.org partner node; set the {s['api_key_env']} environment "
                "variable to your ComfyUI account API key (platform.comfy.org)")
            return None
        if PAID["bought"] >= s["max_paid_per_run"]:
            log(f"images: {s['engine']}: {PAID['bought']} new pictures bought this run, the limit "
                f"(engines.images.max_paid_per_run); '{prompt[:40]}' left as a label")
            return None
        extra = {"api_key_comfy_org": api_key}
    if not comfyui.alive(s["comfyui_url"]):
        log(f"images: ComfyUI not running at {s['comfyui_url']}")
        return None
    graph = comfyui.fill(json.loads(wf.read_text(encoding="utf-8")), values(s, prompt))
    with tempfile.TemporaryDirectory(prefix="vc-image-") as tmp, (lock() if lock and not paid(s) else nullcontext()):
        if extra:
            PAID["bought"] += 1                           # counted before the call: a failed call may still bill
            log(f"images: buying 1 picture from {s['engine']} ({s['quality']} quality, Comfy credits)")
        got = comfyui.run(s["comfyui_url"], graph, Path(tmp), "img_", extra_data=extra)
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(got[0], out)
    rec = record(s, out, prompt)
    side.write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")
    log(f"images: drew {out.name} with {s['engine']}")
    return {"path": str(out), "record": rec}


def wanted(script: dict) -> list[str]:
    """Prompts of the script's illustration beats, in order, once each."""
    out = []
    for seg in script.get("segments", []):
        b = seg.get("visual") or {}
        if isinstance(b, dict) and b.get("type") == "illustration" and clean(b.get("prompt")):
            p = clean(b["prompt"])
            if p not in out:
                out.append(p)
    return out
