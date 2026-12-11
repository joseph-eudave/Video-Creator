"""Thumbnails through a local ComfyUI (owner choice 2026-12-07: Ming-Image 0.2 or MiniMax H3 Image).

    vc thumbs                    every publish package without thumbnails yet
    vc thumbs --topic fourier    one topic      --force  redo      --engine minimax-h3-image

For each package in topics/<t>/out/publish/<id>/ it writes thumb_1..N.png (1280x720) and lists them in
package.json "thumbnails". Postiz then uses thumbnails[0] as the YouTube thumbnail; the others are for
YouTube's built-in A/B test (Test & Compare, set in Studio). Spot-check shows them before approval.

How an image is made: our code writes the title wording (thumbnail_text, else the first words of the title) and
Ming renders scene + title in one image (owner choice: Ming is strong at text). Spot-check the spelling, accents
included. If ComfyUI is not running, the cover frame is used and our overlay draws the title.

Config (config/pipeline.json -> engines.thumbnails):
  engine        "ming-image-0.2" (MIT, default) | "minimax-h3-image" (licence gate: opt-in only)
                | "comfy-core-t2i": config/comfy/core_t2i_api.json, core ComfyUI nodes only, any checkpoint;
                  set its file, steps, cfg, licence and source_url in workflow_values (licence gate applies)
  comfyui_url   "http://127.0.0.1:8188"
  workflows     {"ming-image-0.2": "config/comfy/ming_image_api.json", ...}  exported from ComfyUI (Export API)
  variants      3
  model_text    true    (owner choice 2026-12-07) our code writes the title wording, Ming renders it in the image.
                        false = plain background from the model + title drawn by our overlay
  style         prompt suffix shared by every thumbnail (channel look)
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))

from core import config                                       # noqa: E402
from engines import comfyui                                   # noqa: E402
from visuals import thumbnail                                 # noqa: E402

LICENCES = {"ming-image-0.2": {"licence": "MIT", "source_url": "https://huggingface.co/inclusionAI/Ming-Image-0.2-Design"},
            "minimax-h3-image": {"licence": "minimax-h3-image-community", "source_url": "https://huggingface.co/MiniMaxAI"},
            # core ComfyUI nodes + any checkpoint: its licence comes from engines.thumbnails.workflow_values
            "comfy-core-t2i": {"licence": "unknown", "source_url": None}}
DEFAULT_STYLE = ("bold clean educational illustration, one clear subject, high contrast, deep navy background, "
                 "amber and teal accents, cinematic light")
TEXT_STYLE = ("YouTube thumbnail. Headline text, spelled exactly, with all accents: \"{text}\". Huge heavy sans-serif "
              "letters, off-white with an amber highlight, on the {side} third, readable at small size. "
              "No other text, no watermark, no logo.")


def _cfg() -> dict:
    cfg = config.load()            # pipeline.json + this PC's pipeline.local.json
    t = {"engine": "ming-image-0.2", "comfyui_url": "http://127.0.0.1:8188", "variants": 3, "model_text": True,
         "workflows": {"ming-image-0.2": "config/comfy/ming_image_api.json",
                       "minimax-h3-image": "config/comfy/minimax_h3_image_api.json"},
         "style": DEFAULT_STYLE, "size": [1280, 720], "accent": "#FF9F1C"}
    t.update(cfg.get("engines", {}).get("thumbnails", {}))
    return t


def _licence_info(engine: str, t: dict | None = None) -> dict:
    """Fixed licence for a known model; for the generic workflow, the checkpoint's own (from config)."""
    info = dict(LICENCES.get(engine, {"licence": "unknown", "source_url": None}))
    vals = ((t or {}).get("workflow_values") or {}).get(engine) or {}
    if engine == "comfy-core-t2i":
        info.update({k: vals[k] for k in ("licence", "source_url") if vals.get(k)})
    return info


def _licence_ok(engine: str, t: dict | None = None) -> tuple[bool, str]:
    import licence as gate
    lic = _licence_info(engine, t).get("licence") or "unknown"
    denied = gate.denied(lic) if hasattr(gate, "denied") else any(
        __import__("fnmatch").fnmatch(lic.lower(), p.lower()) for p in gate.DENY_PATTERNS)
    return (not denied), lic


def _prompt(pkg: dict, t: dict, with_text: bool, side: str = "left") -> str:
    subject = pkg.get("thumbnail_prompt") or f"visual metaphor for: {pkg.get('title', '')}"
    p = f"{subject}. {t['style']}"
    if with_text:
        return p + ". " + TEXT_STYLE.format(text=_title(pkg), side=side)
    return p + ", empty space on the " + side + " third, no text, no letters"


def _title(pkg: dict) -> str:
    return pkg.get("thumbnail_text") or " ".join(pkg.get("title", "").split()[:5])


def with_script_packaging(pkg_file: Path, pkg: dict) -> dict:
    """Packages built before the thumbnail fields were copied: take thumbnail_prompt / thumbnail_text from the
    lesson's script (packaging), which the writer always fills."""
    if pkg.get("thumbnail_prompt") and pkg.get("thumbnail_text"):
        return pkg
    script = pkg_file.parents[3] / "lessons" / str(pkg.get("lesson")) / f"script.{pkg.get('language', 'en')}.json"
    try:
        pk = json.loads(script.read_text(encoding="utf-8")).get("packaging") or {}
    except (OSError, ValueError):
        return pkg
    return {**pkg, **{k: pk[k] for k in ("thumbnail_prompt", "thumbnail_text") if pk.get(k) and not pkg.get(k)}}


def make(pkg_file: Path, t: dict, force=False, log=print) -> list[str]:
    d = pkg_file.parent
    pkg = json.loads(pkg_file.read_text(encoding="utf-8"))
    if pkg.get("thumbnails") and not force:
        return pkg["thumbnails"]
    pkg = with_script_packaging(pkg_file, pkg)
    if not pkg.get("thumbnail_prompt"):
        log(f"thumbnails: {d.name}: the script has no thumbnail_prompt; using the title as the subject")
    engine = t["engine"]
    ok, lic = _licence_ok(engine, t)
    if not ok:
        log(f"thumbnails: engine {engine} ({lic}) is blocked by the licence gate; using ming-image-0.2")
        engine = "ming-image-0.2"
    wf_path = ROOT / t["workflows"].get(engine, "")
    raw_dir = d / ".thumbs"
    bases: list[Path] = []
    source = engine
    if wf_path.is_file() and comfyui.alive(t["comfyui_url"]):
        wf = json.loads(wf_path.read_text(encoding="utf-8"))
        w, h = t["size"]
        gw, gh = (w // 16) * 16 + (16 if w % 16 else 0), (h // 16) * 16 + (16 if h % 16 else 0)
        for i in range(int(t["variants"])):
            side = "left" if i % 2 == 0 else "right"
            neg = "misspelled text, extra text, watermark, logo, blurry" if t["model_text"] else "text, letters, watermark, logo, blurry"
            vals = {"prompt": _prompt(pkg, t, t["model_text"], side), "negative": neg,
                    "width": gw, "height": gh, "seed": random.randint(1, 2**31 - 1),
                    **{k: v for k, v in ((t.get("workflow_values") or {}).get(engine) or {}).items()
                       if k not in ("licence", "source_url") and not k.startswith("_")}}
            bases += comfyui.run(t["comfyui_url"], comfyui.fill(wf, vals), raw_dir, f"{engine}_{i + 1}_")[:1]
            log(f"thumbnails: {d.name} variant {i + 1} from {engine}")
    else:
        why = "workflow file missing: " + str(wf_path.relative_to(ROOT)) if not wf_path.is_file() else "ComfyUI not running"
        cover = d / pkg.get("cover", "cover.png")
        if not cover.is_file():
            log(f"thumbnails: {d.name}: {why} and no cover frame; skipped")
            return []
        log(f"thumbnails: {d.name}: {why}; using the cover frame")
        bases, source = [cover], "cover-frame"
    out = []
    accents = [t["accent"], "#2EC4B6", "#F4F1EA"]
    for i, b in enumerate(bases):
        text = None if (t["model_text"] and source != "cover-frame") else _title(pkg)
        p = thumbnail.compose(b, d / f"thumb_{i + 1}.png", text, tuple(t["size"]), accents[i % 3],
                              side="left" if i % 2 == 0 else "right", font_dir=ROOT / "library" / "fonts")
        out.append(p.name)
    pkg = json.loads(pkg_file.read_text(encoding="utf-8"))
    pkg["thumbnails"] = out
    pkg["thumbnail_source"] = source
    if source != "cover-frame":
        pkg.setdefault("licences", [])
        pkg["licences"] = [r for r in pkg["licences"] if r.get("engine") != engine] + [
            {"path": "thumb_*.png", "engine": engine, "commercial_ok": True, **_licence_info(engine, t)}]
    pkg_file.write_text(json.dumps(pkg, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


def run(topic: str | None = None, force=False, engine: str | None = None, log=print) -> int:
    t = _cfg()
    if engine:
        t["engine"] = engine
    pat = f"{topic or '*'}/out/publish/*/package.json"
    files = sorted((ROOT / "topics").glob(pat))
    if not files:
        log("thumbnails: no publish packages found (build first)")
        return 0
    n = 0
    for f in files:
        try:
            n += bool(make(f, t, force, log))
        except comfyui.ComfyError as e:
            log(f"thumbnails: {f.parent.name}: {e}")
    log(f"thumbnails: {n}/{len(files)} packages have thumbnails")
    return 0


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="vc thumbs")
    ap.add_argument("--topic")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--engine", choices=sorted(LICENCES))
    a = ap.parse_args(argv)
    return run(a.topic, a.force, a.engine)


if __name__ == "__main__":
    sys.exit(main())
