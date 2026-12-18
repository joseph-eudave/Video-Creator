"""Check a model against its reference sheet and make side-by-side comparisons.

Three kinds of evidence, written to ``<model_dir>/out/verify/``:

1. **Numbers**: every fact with a ``check`` is measured on the built model and
   compared within its tolerance (default 3 % for stated facts, 5 % for facts
   measured from a photo).
2. **Silhouette**: for every view with ``match_image``, an orthographic black-on-white
   render is compared row by row with the reference photo's silhouette, both scaled
   to millimetres (``vc3d.imgmeasure.compare``).
3. **Pictures**: a side-by-side of the reference, the model rendered from the
   matching camera, and the two silhouettes overlaid (orange = only in the photo,
   blue = only in the model).

``report.json`` is for agents; ``report.md`` is for people. The step passes when
every check passes, no expected part is missing and every silhouette's mean
difference is within ``SILHOUETTE_MEAN_MM`` (or the view's ``silhouette_tolerance_mm``).
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from . import blend, compose, imgmeasure
from . import refsheet as rs

SILHOUETTE_MEAN_MM = 1.0


def _check_fact(f: dict, measured: float) -> dict:
    chk = f["check"]
    target = float(f["value"])
    tol = chk.get("tolerance", 0.03 if f["kind"] == "stated" else 0.05)
    mode = chk.get("compare", "eq")
    if mode == "le":
        ok = measured <= target * (1 + tol)
    elif mode == "ge":
        ok = measured >= target * (1 - tol)
    else:
        ok = abs(measured - target) <= tol * abs(target)
    return {"fact": f["id"], "label": f["label"], "kind": f["kind"], "target": target,
            "measured": round(measured, 2), "diff_pct": round(100 * (measured - target) / target, 1),
            "tolerance_pct": round(100 * tol, 1), "compare": mode, "pass": bool(ok)}


def verify(model_dir: str | Path, samples: int = 48, pictures: bool = True) -> dict:
    model_dir = Path(model_dir).resolve()
    out = model_dir / "out" / "verify"
    out.mkdir(parents=True, exist_ok=True)
    sheet = rs.load(model_dir)  # raises on any sheet problem
    mod, D, handle, build_s = blend.build(model_dir)
    root = blend.root_obj(handle)
    parts = blend.part_meshes(root.name)
    expected = [p["name"] for p in sheet.data.get("parts", [])]
    missing = [p for p in expected if p not in parts]
    unlisted = sorted(p for p in parts if p not in expected and p != root.name)
    joints_missing = [p for p in mod.EXPLODE if p not in parts]

    checks = []
    for f in sheet.data["facts"]:
        if f.get("check") and f["check"].get("type") != "none":
            checks.append(_check_fact(f, blend.measure(f["check"], root.name)))

    used = D.used()
    numeric_facts = [f["id"] for f in sheet.data["facts"] if isinstance(f["value"], (int, float))]
    checked = {c["fact"] for c in checks}
    unused = [fid for fid in numeric_facts if fid not in used and fid not in checked]
    faces = sum(len(o.data.polygons) for o in blend.meshes())

    report = {
        "object": sheet.data["object"], "title": sheet.data["title"],
        "build_seconds": round(build_s, 2), "faces": faces,
        "parts": sorted(p for p in parts if p != root.name),
        "parts_missing": missing, "parts_not_in_sheet": unlisted, "explode_parts_missing": joints_missing,
        "checks": checks,
        "values_used": used,
        "values_by_kind": D.summary()["by_kind"],
        "facts_not_used": unused,
        "cosmetic_constants": getattr(mod, "COSMETIC", {}),
        "silhouettes": [], "pictures": [],
    }

    for vname, view in mod.VIEWS.items():
        if not view.get("match_image"):
            continue
        img = sheet.image(view["match_image"])
        scale_fact = img.get("scale_fact", "overall_length")
        ref_path = sheet.root / img["file"]
        sil = blend.render_silhouette(model_dir, vname, out / f"{vname}_silhouette.png")
        model_mask = imgmeasure.silhouette(sil["png"], threshold=128)
        model_prof = imgmeasure.mask_profile(model_mask, mm_per_px=sil["mm_per_px"])
        ref_mask = imgmeasure.silhouette(ref_path, threshold=img.get("silhouette_threshold", 225))
        ref_prof = imgmeasure.mask_profile(ref_mask, height_mm=sheet.value(scale_fact))
        cmp = imgmeasure.compare(ref_prof, model_prof)
        tol = view.get("silhouette_tolerance_mm", SILHOUETTE_MEAN_MM)
        entry = {"view": vname, "image": img["id"], "scale_fact": scale_fact,
                 "mean_abs_diff_mm": cmp["mean_abs_diff_mm"], "max_abs_diff_mm": cmp["max_abs_diff_mm"],
                 "max_diff_at_z_mm": cmp["max_diff_at_z_mm"], "share_within_5pct": cmp["share_within_5pct"],
                 "tolerance_mm": tol, "pass": cmp["mean_abs_diff_mm"] <= tol}
        (out / f"{vname}_profiles.json").write_text(json.dumps(cmp))
        report["silhouettes"].append(entry)
        if pictures:
            r = blend.render(model_dir, vname, out / f"{vname}_render.png", samples=samples)
            ref_img = compose.crop_to_mask(Image.open(ref_path).convert("RGB"), ref_mask)
            model_img = compose.crop_to_anchors(Image.open(r["png"]), r["anchors"])
            ov = compose.overlay(ref_mask, model_mask, 900)
            notes = [f"Silhouette: mean difference {cmp['mean_abs_diff_mm']} mm, largest "
                     f"{cmp['max_abs_diff_mm']} mm at {cmp['max_diff_at_z_mm']} mm up; "
                     f"{round(100 * cmp['share_within_5pct'])} % of heights within 5 %.",
                     f"Reference: {img['author']}, {img['licence']} (modelling reference only)."]
            pic = compose.side_by_side([("Reference photo", ref_img), ("Model, same view", model_img),
                                        ("Overlay: orange photo, blue model", ov)],
                                       f"{sheet.data['title']}: {vname} view vs reference", notes,
                                       out / f"compare_{vname}.png")
            report["pictures"].append(str(pic))

    for vname, view in mod.VIEWS.items():
        if view.get("compare_image") and pictures:
            img = sheet.image(view["compare_image"])
            r = blend.render(model_dir, vname, out / f"{vname}_render.png", samples=samples)
            ref_img = Image.open(sheet.root / img["file"]).convert("RGB")
            model_img = compose.crop_to_anchors(Image.open(r["png"]), r["anchors"], pad=0.04)
            notes = [view.get("compare_note", "Visual comparison only: the camera is matched by eye."),
                     f"Reference: {img['author']}, {img['licence']} (modelling reference only)."]
            pic = compose.side_by_side([("Reference photo", ref_img), ("Model, similar view", model_img)],
                                       f"{sheet.data['title']}: {vname} view vs reference", notes,
                                       out / f"compare_{vname}.png")
            report["pictures"].append(str(pic))

    report["pass"] = (all(c["pass"] for c in checks) and not missing and not joints_missing
                      and all(s["pass"] for s in report["silhouettes"]))
    (out / "report.json").write_text(json.dumps(report, indent=1))
    (out / "report.md").write_text(to_markdown(report))
    return report


def to_markdown(r: dict) -> str:
    lines = [f"# Verify report: {r['title']}", "",
             f"**Result: {'PASS' if r['pass'] else 'FAIL'}**", "",
             f"- Built in {r['build_seconds']} s, {r['faces']} faces, {len(r['parts'])} parts",
             f"- Values used by the model: {r['values_by_kind']}",
             f"- Parts missing from the model: {r['parts_missing'] or 'none'}",
             f"- Parts not listed in the sheet: {r['parts_not_in_sheet'] or 'none'}",
             f"- Facts not used or checked: {r['facts_not_used'] or 'none'}", "",
             "## Size checks", "", "| fact | kind | target mm | model mm | diff | tolerance | result |",
             "|---|---|---|---|---|---|---|"]
    for c in r["checks"]:
        lines.append(f"| {c['label']} (`{c['fact']}`) | {c['kind']} | {c['target']} | {c['measured']} | "
                     f"{c['diff_pct']} % | {c['compare']} {c['tolerance_pct']} % | {'pass' if c['pass'] else 'FAIL'} |")
    if r["silhouettes"]:
        lines += ["", "## Silhouette vs reference photo", "",
                  "| view | image | mean diff mm | largest diff mm (at z) | heights within 5 % | result |",
                  "|---|---|---|---|---|---|"]
        for s in r["silhouettes"]:
            lines.append(f"| {s['view']} | `{s['image']}` | {s['mean_abs_diff_mm']} | {s['max_abs_diff_mm']} "
                         f"({s['max_diff_at_z_mm']}) | {round(100 * s['share_within_5pct'])} % | "
                         f"{'pass' if s['pass'] else 'FAIL'} |")
    est = [k for k, v in r["values_used"].items() if v["kind"] == "estimated"]
    if est:
        lines += ["", "## Estimated sizes (no source; say so if a video states them)", "",
                  ", ".join(f"`{e}`" for e in est)]
    if r["pictures"]:
        lines += ["", "## Pictures", ""] + [f"- {Path(p).name}" for p in r["pictures"]]
    lines.append("")
    return "\n".join(lines)
