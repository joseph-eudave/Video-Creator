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
  engine        "ideogram-4.6-local" (owner choice 2026-12-21): the open weights in the local ComfyUI, free; needs
                  yearly revenue under US$1M (engines/comfyui.py LICENCES)
                | "ideogram-4.6": Comfy.org partner node, paid per picture. Key, quality and
                  max_paid_per_run come from engines.images (engines/comfy_images.py); a package the cap leaves
                  out keeps no thumbnail and is done on the next run
                | "ming-image-0.2" (MIT, local) | "minimax-h3-image" (licence gate: opt-in only)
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
import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))

from core import config                                       # noqa: E402
from engines import comfy_images, comfyui                     # noqa: E402
from visuals import thumbnail                                 # noqa: E402

LICENCES = comfyui.LICENCES                  # image models' licences: one gate for thumbnails and scene images
DEFAULT_STYLE = ("bold clean educational illustration, one clear subject, high contrast, deep navy background, "
                 "amber and teal accents, cinematic light")
# lessons in the 3D style: the thumbnail looks like the animations inside the video (owner's choice 2026-12-21)
STYLE_3D = ("Striking 3D render in the look of an educational animation: matte dark grey objects, dramatic studio light "
            "with a strong rim light, plain flat very dark navy background (#0B1726), no floor, no people, one clear subject. Where air is "
            "shown, it is a wide block of hundreds of small solid matte balls hanging still, all the same size: upright "
            "stripes of tightly packed amber balls between stripes of widely spaced blue balls. No spray, no beams, "
            "no rays, no glow, no sparks, no trails")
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
    im = comfy_images.settings(cfg)                 # one key, quality and spending cap for every paid picture
    return {**{k: im[k] for k in ("quality", "api_key_env", "max_paid_per_run")}, **t}


_licence_info = comfyui.licence_info
_licence_ok = comfyui.licence_ok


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


def look(pkg_file: Path, pkg: dict, t: dict) -> dict:
    """What this lesson changes: STYLE_3D when its script is in the 3D style; a 9:16 picture when the video exists only
    in vertical; packaging.thumbnail_prompts (a list) gives each variant its own idea."""
    topic = pkg_file.parents[3]
    f = topic / "lessons" / str(pkg.get("lesson")) / f"script.{pkg.get('language', 'en')}.json"
    script, plan = _json(f), _json(topic / "plan.json")
    t = dict(t)
    if script.get("animation_style") == "3d":
        t["style"] = t.get("style_3d") or STYLE_3D
    ideas = [p for p in (script.get("packaging") or {}).get("thumbnail_prompts") or [] if isinstance(p, str) and p.strip()]
    if ideas:
        t["prompts"] = ideas
    spec = next((x for x in plan.get("lessons") or [] if x.get("id") == pkg.get("lesson")), {})
    if (spec.get("visuals") or {}).get("orientation") == "vertical" and not pkg.get("video_horizontal"):
        t.update(size=[1080, 1920], draw=[720, 1280])          # drawn at the 16:9 pixel count (8 GB card), then enlarged
    return t


def _json(f: Path) -> dict:
    try:
        d = json.loads(f.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def make(pkg_file: Path, t: dict, force=False, log=print) -> list[str]:
    d = pkg_file.parent
    pkg = json.loads(pkg_file.read_text(encoding="utf-8"))
    if pkg.get("thumbnails") and not force:
        return pkg["thumbnails"]
    pkg = with_script_packaging(pkg_file, pkg)
    t = look(pkg_file, pkg, t)
    if not pkg.get("thumbnail_prompt"):
        log(f"thumbnails: {d.name}: the script has no thumbnail_prompt; using the title as the subject")
    engine = t["engine"]
    ok, lic = _licence_ok(engine, t)
    if not ok:
        log(f"thumbnails: engine {engine} ({lic}) is blocked by the licence gate; using ming-image-0.2")
        engine = "ming-image-0.2"
    wf_path = ROOT / t["workflows"].get(engine, "")
    paid = comfy_images.paid({"engine": engine})
    api_key = os.environ.get(t.get("api_key_env") or "COMFY_ORG_API_KEY", "").strip() if paid else ""
    raw_dir = d / ".thumbs"
    bases: list[Path] = []
    source = engine
    if wf_path.is_file() and (api_key or not paid) and comfyui.alive(t["comfyui_url"]):
        n, cap = int(t["variants"]), int(t.get("max_paid_per_run", 3))
        if paid and comfy_images.PAID["bought"] + n > cap:
            log(f"thumbnails: {d.name}: left for the next run, {n} more pictures would pass the limit of {cap} per run "
                "(engines.images.max_paid_per_run)")
            return []
        wf = json.loads(wf_path.read_text(encoding="utf-8"))
        w, h = t.get("draw") or t["size"]
        gw, gh = (w // 16) * 16 + (16 if w % 16 else 0), (h // 16) * 16 + (16 if h % 16 else 0)
        for i in range(n):
            side = "top" if h > w else "left" if i % 2 == 0 else "right"
            idea = {**pkg, "thumbnail_prompt": t["prompts"][i % len(t["prompts"])]} if t.get("prompts") else pkg
            neg = "misspelled text, extra text, watermark, logo, blurry" if t["model_text"] else "text, letters, watermark, logo, blurry"
            vals = {"prompt": _prompt(idea, t, t["model_text"], side), "negative": neg,
                    "width": gw, "height": gh, "seed": random.randint(1, 2**31 - 1),
                    **{k: v for k, v in ((t.get("workflow_values") or {}).get(engine) or {}).items()
                       if k not in ("licence", "source_url") and not k.startswith("_")}}
            if engine.startswith("ideogram"):           # no negative input: say it in the prompt
                vals.update(prompt=f"{vals['prompt']} Avoid: {neg}.", size=comfy_images.ideogram_size(w, h),
                            quality=t.get("quality") or "low")
            if paid:
                comfy_images.PAID["bought"] += 1        # counted before the call: a failed call may still bill
            bases += comfyui.run(t["comfyui_url"], comfyui.fill(wf, vals), raw_dir, f"{engine}_{i + 1}_",
                                 extra_data={"api_key_comfy_org": api_key} if paid else None)[:1]
            log(f"thumbnails: {d.name} variant {i + 1} from {engine}")
    else:
        why = "workflow file missing: " + str(wf_path.relative_to(ROOT)) if not wf_path.is_file() else \
            f"{engine} is paid and the {t.get('api_key_env')} environment variable is not set" if paid and not api_key \
            else "ComfyUI not running"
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


def pick(pkg_file: Path, n: int, log=print) -> bool:
    """The owner's choice: variant n goes first (it is the one published and copied to output/). Draws nothing."""
    names = [f"thumb_{i}.png" for i in range(1, 10) if (pkg_file.parent / f"thumb_{i}.png").is_file()]
    first = f"thumb_{n}.png"
    if first not in names:
        log(f"thumbnails: {pkg_file.parent.name}: there is no {first}")
        return False
    pkg = json.loads(pkg_file.read_text(encoding="utf-8"))
    pkg["thumbnails"] = [first] + [x for x in names if x != first]
    pkg.setdefault("thumbnail_source", next((r.get("engine") for r in pkg.get("licences") or []
                                             if r.get("path") == "thumb_*.png"), "cover-frame"))
    pkg_file.write_text(json.dumps(pkg, indent=2, ensure_ascii=False), encoding="utf-8")
    log(f"thumbnails: {pkg_file.parent.name}: {first} is the chosen one")
    return True


def run(topic: str | None = None, force=False, engine: str | None = None, log=print, choose: int | None = None) -> int:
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
            n += pick(f, choose, log) if choose else bool(make(f, t, force, log))
        except comfyui.ComfyError as e:
            log(f"thumbnails: {f.parent.name}: {e}")
            continue
        try:                                        # a video already in output/ gets its new thumbnail there too
            from core import outbox
            outbox.refresh_package(config.load(), f, log)
        except OSError as e:
            log(f"thumbnails: {f.parent.name}: output copy: {e}")
    log(f"thumbnails: {n}/{len(files)} packages have thumbnails")
    return 0


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="vc thumbs")
    ap.add_argument("--topic")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--engine", choices=sorted(LICENCES))
    ap.add_argument("--pick", type=int)
    a = ap.parse_args(argv)
    return run(a.topic, a.force, a.engine, choose=a.pick)


if __name__ == "__main__":
    sys.exit(main())
