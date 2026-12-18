"""Command line for the reference-grounded 3D step.

    python -I run.py validate  <object_dir>          check the reference sheet, write refsheet.md
    python -I run.py measure-image <png> --height MM [--z Z0 Z1 ...] [--csv out.csv]
    python -I run.py build     <object_dir>          build once, print parts and timing
    python -I run.py render    <object_dir> <view> [--samples N] [--label]
    python -I run.py verify    <object_dir> [--samples N] [--no-pictures]
    python -I run.py export    <object_dir>          GLB (with joints), USDA, exploded GLB
    python -I run.py all       <object_dir> [--samples N]   validate, verify, every view, labels, export
    python -I run.py teardown  <object_dir> [--seconds S] [--res W H] [--samples N] [--test]
                                                     animated teardown MP4 with a sound-driven part
    python -I run.py new       <object_name>         start a new object from the template

3D explainer clips from a plan (any object, any explanation; see kb/explainer-plans.md):
    python -I run.py parts         <object_dir>                  part names, labels, what comes apart
    python -I run.py plan-menu                                   every choice a plan can make
    python -I run.py plan-template <object_dir> [--out FILE]     a starting plan to edit
    python -I run.py plan-schema   <object_dir> [--out FILE]     JSON Schema for a local model's structured output
    python -I run.py plan-prompt   <object_dir> --brief "..."   full prompt for a small local model (+ schema)
    python -I run.py plan-check    <object_dir> <plan.json>      check + tidy a plan; lists what to fix
    python -I run.py explain       <object_dir> <plan.json> [--test] [--samples N] [--name NAME]
                                                     render the plan (--test: 6 frames + sheet.png)

Every command prints one JSON object on its last line, so an agent can read the result.
"""
from __future__ import annotations

import argparse
import re
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def _print(obj):
    print(json.dumps(obj, default=str))


def cmd_validate(a):
    from . import refsheet as rs
    sheet = rs.load(a.object_dir, strict=False)
    md = rs.write_markdown(sheet) if not sheet.problems else None
    _print({"ok": not sheet.problems, "problems": sheet.problems, "markdown": str(md) if md else None})
    return 0 if not sheet.problems else 1


def cmd_measure_image(a):
    from . import imgmeasure as im
    prof = im.image_profile(a.png, a.height, threshold=a.threshold)
    if a.csv:
        prof.save_csv(a.csv)
    zs = a.z or []
    pairs = [(zs[i], zs[i + 1]) for i in range(0, len(zs) - 1, 2)]
    _print({"mm_per_px": prof.mm_per_px, "bbox_px": prof.bbox_px,
            "widths": [{"z": [z0, z1], "width_mm": round(prof.width_at(z0, z1), 2),
                        "method": im.method_string(Path(a.png).stem, "<scale fact>", z0, z1, a.threshold)}
                       for z0, z1 in pairs]})
    return 0


def cmd_build(a):
    from . import blend
    mod, D, handle, secs = blend.build(a.object_dir)
    root = blend.root_obj(handle)
    parts = blend.part_meshes(root.name)
    lo, hi = blend.bbox(blend.meshes())
    _print({"seconds": round(secs, 2), "parts": sorted(parts), "size_mm": [round(v, 2) for v in (hi - lo)],
            "values": D.summary()})
    return 0


def cmd_render(a):
    from . import blend, compose
    out = Path(a.object_dir) / "out"
    out.mkdir(exist_ok=True)
    r = blend.render(a.object_dir, a.view, out / f"{a.view}.png", samples=a.samples)
    if a.label:
        r["labelled"] = str(compose.labelled(r["png"], r["anchors"], out / f"{a.view}_labelled.png"))
    _print(r)
    return 0


def cmd_verify(a):
    from . import verify
    r = verify.verify(a.object_dir, samples=a.samples, pictures=not a.no_pictures)
    _print({"pass": r["pass"], "report": str(Path(a.object_dir) / "out" / "verify" / "report.md"),
            "failed_checks": [c for c in r["checks"] if not c["pass"]],
            "silhouettes": r["silhouettes"], "pictures": r["pictures"]})
    return 0 if r["pass"] else 1


def cmd_export(a):
    from . import blend
    name = Path(a.object_dir).resolve().name
    _print(blend.export(a.object_dir, Path(a.object_dir) / "out", name))
    return 0


def cmd_all(a):
    rc = cmd_validate(a)
    if rc:
        return rc
    from . import blend, compose, verify
    v = verify.verify(a.object_dir, samples=a.samples)
    mod = blend.load_model(a.object_dir)
    out = Path(a.object_dir) / "out"
    renders = []
    for view, spec in mod.VIEWS.items():
        if spec.get("match_image") or spec.get("compare_image"):
            continue  # already rendered by verify
        r = blend.render(a.object_dir, view, out / f"{view}.png", samples=a.samples)
        r["labelled"] = str(compose.labelled(r["png"], r["anchors"], out / f"{view}_labelled.png"))
        renders.append(r)
    ex = blend.export(a.object_dir, out, Path(a.object_dir).resolve().name)
    _print({"pass": v["pass"], "report": str(out / "verify" / "report.md"), "pictures": v["pictures"],
            "renders": renders, "export": ex})
    return 0 if v["pass"] else 1


def cmd_teardown(a):
    from . import animate, blend
    mod = blend.load_model(a.object_dir)
    out = Path(a.object_dir) / "out" / "teardown"
    nframes = int(round(a.seconds * animate.FPS))
    # --test renders 6 spread-out frames and a contact sheet instead of the clip.
    frames = [int(nframes * k / 6) for k in range(6)] if a.test else None
    r = animate.teardown(a.object_dir, out, seconds=a.seconds, res=tuple(a.res), samples=a.samples,
                         frames=frames, sound_start=a.sound_start)
    if a.test:
        r["sheet"] = str(animate.contact_sheet(out))
    else:
        r.update(animate.finish(out, out / f"{Path(a.object_dir).name}_teardown.mp4"))
    _print(r)
    return 0


def _info(object_dir):
    """The object's part list, from out/parts.json when it is newer than model.py."""
    f = Path(object_dir) / "out" / "parts.json"
    m = Path(object_dir) / "model.py"
    if f.exists() and f.stat().st_mtime >= m.stat().st_mtime:
        return json.loads(f.read_text())
    from . import animate
    return animate.part_info(object_dir)


def _teardown_cfg(object_dir):
    from . import blend
    return getattr(blend.load_model(object_dir), "TEARDOWN", None)


def cmd_parts(a):
    from . import animate
    info = animate.part_info(a.object_dir)
    _print({"ok": True, **info, "next": "plan-template, then edit the plan, then plan-check"})
    return 0


def cmd_plan_menu(a):
    from . import plan
    _print(plan.menu())
    return 0


def cmd_plan_template(a):
    from . import plan
    info = _info(a.object_dir)
    p = plan.template(info, _teardown_cfg(a.object_dir) if info.get("has_teardown_setting") else None)
    if a.out:
        Path(a.out).write_text(json.dumps(p, indent=1))
    _print({"ok": True, "plan": p, "saved": a.out})
    return 0


def cmd_plan_schema(a):
    from . import plan
    sch = plan.schema(_info(a.object_dir))
    if a.out:
        Path(a.out).write_text(json.dumps(sch, indent=1))
    _print({"ok": True, "schema": sch, "saved": a.out})
    return 0


def cmd_plan_prompt(a):
    from . import plan
    info = _info(a.object_dir)
    text = plan.prompt(info, a.brief)
    if a.out:
        Path(a.out).write_text(text)
    _print({"ok": True, "prompt": text, "schema": plan.schema(info), "saved": a.out})
    return 0


def _check(a):
    from . import plan
    text = Path(a.plan).read_text()
    r = plan.check(text, _info(a.object_dir), a.object_dir)
    if r["plan"] is not None:
        src = Path(a.plan)
        checked = src if src.name.endswith(".checked.json") else src.with_suffix(".checked.json")
        checked.write_text(json.dumps(r["plan"], indent=1))
        r["saved"] = str(checked)
    r["next"] = ("fix each problem in your plan file (where / fix), then run plan-check again"
                 if r["problems"] else "explain --test, look at sheet.png, then explain")
    return r


def cmd_plan_check(a):
    r = _check(a)
    _print(r)
    return 0 if r["ok"] else 1


def cmd_explain(a):
    from . import animate
    r = _check(a)
    if not r["ok"]:
        _print(r)
        return 1
    p = r["plan"]
    name = a.name or Path(a.plan).stem.replace(".checked", "")
    out = Path(a.object_dir) / "out" / "explain" / name
    secs = sum(b["seconds"] for b in p["beats"])
    n = int(round(secs * animate.FPS))
    frames = sorted({min(n - 1, int(n * k / 6 + animate.FPS * 0.9)) for k in range(6)}) if a.test else None
    res = animate.render_plan(a.object_dir, out, p, samples=a.samples, frames=frames)
    if a.test:
        res["sheet"] = str(animate.contact_sheet(out))
        res["next"] = "look at sheet.png: titles readable, labels on their parts, nothing cut off; then run without --test"
    else:
        res.update(animate.finish(out, out / f"{Path(a.object_dir).name}_{name}.mp4"))
    res["changes"] = r["changes"]
    _print(res)
    return 0


def cmd_new(a):
    if not re.match(r"^[a-z][a-z0-9_]*$", a.name):
        _print({"ok": False, "error": "name must be lower_snake_case, e.g. condenser_mic"})
        return 1
    dst = HERE / "examples" / a.name
    if dst.exists():
        _print({"ok": False, "error": f"{dst} exists"})
        return 1
    shutil.copytree(HERE / "templates" / "object", dst)
    (dst / "refs").mkdir(exist_ok=True)
    for f in (dst / "refsheet.json", dst / "model.py"):
        f.write_text(f.read_text().replace("__OBJECT__", a.name))
    _print({"ok": True, "dir": str(dst), "next": "fill refsheet.json (sources, facts, images), then model.py"})
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="vc3d")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("validate", "build", "export"):
        s = sub.add_parser(name)
        s.add_argument("object_dir")
    s = sub.add_parser("measure-image")
    s.add_argument("png")
    s.add_argument("--height", type=float, required=True)
    s.add_argument("--z", type=float, nargs="*")
    s.add_argument("--csv")
    s.add_argument("--threshold", type=int, default=225)
    s = sub.add_parser("render")
    s.add_argument("object_dir")
    s.add_argument("view")
    s.add_argument("--samples", type=int, default=64)
    s.add_argument("--label", action="store_true")
    for name in ("verify", "all"):
        s = sub.add_parser(name)
        s.add_argument("object_dir")
        s.add_argument("--samples", type=int, default=48)
        s.add_argument("--no-pictures", action="store_true")
    s = sub.add_parser("teardown")
    s.add_argument("object_dir")
    s.add_argument("--seconds", type=float, default=12.0)
    s.add_argument("--sound-start", type=float, default=7.0)
    s.add_argument("--res", type=int, nargs=2, default=[720, 1280])
    s.add_argument("--samples", type=int, default=24)
    s.add_argument("--test", action="store_true")
    s = sub.add_parser("new")
    s.add_argument("name")
    s = sub.add_parser("parts")
    s.add_argument("object_dir")
    sub.add_parser("plan-menu")
    for name in ("plan-template", "plan-schema"):
        s = sub.add_parser(name)
        s.add_argument("object_dir")
        s.add_argument("--out")
    s = sub.add_parser("plan-prompt")
    s.add_argument("object_dir")
    s.add_argument("--brief", required=True)
    s.add_argument("--out")
    s = sub.add_parser("plan-check")
    s.add_argument("object_dir")
    s.add_argument("plan")
    s = sub.add_parser("explain")
    s.add_argument("object_dir")
    s.add_argument("plan")
    s.add_argument("--samples", type=int, default=24)
    s.add_argument("--test", action="store_true")
    s.add_argument("--name")
    a = p.parse_args(argv)
    if getattr(a, "object_dir", None):  # Blender can change the working folder, so fix the path now
        a.object_dir = str(Path(a.object_dir).resolve())
    for attr in ("png", "csv", "plan", "out"):
        if getattr(a, attr, None):
            setattr(a, attr, str(Path(getattr(a, attr)).resolve()))
    return {"validate": cmd_validate, "measure-image": cmd_measure_image, "build": cmd_build,
            "render": cmd_render, "verify": cmd_verify, "export": cmd_export, "all": cmd_all,
            "teardown": cmd_teardown, "new": cmd_new, "parts": cmd_parts, "plan-menu": cmd_plan_menu,
            "plan-template": cmd_plan_template, "plan-schema": cmd_plan_schema,
            "plan-check": cmd_plan_check, "plan-prompt": cmd_plan_prompt, "explain": cmd_explain}[a.cmd](a)
