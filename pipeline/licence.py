"""Licence gate. Deny by default; exit 3; name the file.

A record that is missing, unreadable or short of a field is a failure, not a
warning. Social publishing is commercial use, so 'non-commercial' fails.
"""

from __future__ import annotations

import fnmatch
import json
import os

# Licence strings as they appear in HF metadata and vendor pages, verified
# 2026-12-06 (see skill/video-creator/references/models-and-licences.md).
DENY_PATTERNS = [
    "CC-BY-NC*", "*noncommercial*", "*non-commercial*",
    "CPML", "*cpml*", "coqui-public-model-license*",          # XTTS-v2
    "flux-1-dev-non-commercial*",                              # FLUX.1-dev
    "stabilityai-ai-community*",                               # SD3.5: opt-in only (still off)
    # "stable-audio-community*"  Stable Audio 3 / Open: opted in 2026-12-06 (owner; < US$1M, Stability registration required)
    "fair-ai-public-license*", "faipl*",                       # Illustrious, Pony v6 (modified)
    "fish-audio-research*",                                    # Fish S2-Pro: non-commercial
    # "fish-audio-community*"  Fish Drama 3: opted in 2026-12-06 (owner confirmed revenue < US$500k incl. affiliates)
    "mixkit-restricted*",                                      # Mixkit Restricted License (not "unrestricted")
    "remarc*",                                                 # BBC Sound Effects free tier
    "research*", "personal-use*", "unknown", "unread", "editorial*",
    "minimax-h3*",                                             # H3 Image: owner must confirm licence first
    # territory clauses that exclude the EU (the channel works from Spain): reports/3D AI assets and audio tools.md
    "tencent-hunyuan*", "*hunyuan3d*",                         # Hunyuan3D 2.x / 2mini / Omni: EU, UK, KR excluded
    "pixal3d*",                                                # HF card: custom licence, EU access disallowed
]

REQUIRED_FIELDS = ("path", "licence", "source_url", "commercial_ok")

# Conditional licences: allowed only when the condition's evidence field is filled.
#   attribution_required -> credit_line      (CC-BY, Mazwai CC, Uppbeat free, OpenAIR CC-BY)
#   disclosure_required  -> disclosure_line  (LTX-Video Attachment A(e): label as machine generated)
CONDITIONS = (("attribution_required", "credit_line"),
              ("disclosure_required", "disclosure_line"))


def _load(project: str) -> list[dict]:
    """Records live in <project>/licences.json, plus any model sidecars."""
    records: list[dict] = []
    path = os.path.join(project, "licences.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as fh:
            data = json.load(fh)
        records.extend(data.get("records", data if isinstance(data, list) else []))
    models_dir = os.path.join(project, "models")
    if os.path.isdir(models_dir):
        for name in sorted(os.listdir(models_dir)):
            sidecar = os.path.join(models_dir, name, "licence.json")
            if os.path.exists(sidecar):
                with open(sidecar, encoding="utf-8-sig") as fh:
                    rec = json.load(fh)
                rec.setdefault("path", f"models/{name}")
                records.append(rec)
    return records


def _denied_by_class(licence: str) -> bool:
    value = (licence or "").strip()
    if not value:
        return True
    return any(fnmatch.fnmatch(value.lower(), p.lower()) for p in DENY_PATTERNS)


def check(project: str, platform: str | None = None) -> dict:
    records = _load(project)
    denied, warnings, ok = [], [], 0

    for rec in records:
        path = rec.get("path") or "<unnamed>"
        missing = [f for f in REQUIRED_FIELDS if f not in rec]
        if missing:
            denied.append({"path": path, "reason": f"missing fields: {', '.join(missing)}"})
            continue
        if _denied_by_class(str(rec.get("licence", ""))):
            denied.append({"path": path, "reason": f"licence class {rec.get('licence')!r} fails commercial use"})
            continue
        if rec.get("commercial_ok") is not True:
            denied.append({"path": path, "reason": f"commercial_ok is {rec.get('commercial_ok')!r}, not true"})
            continue
        scopes = rec.get("platform_scope")
        if platform and scopes and platform not in scopes:
            denied.append({"path": path, "reason": f"platform_scope {scopes} excludes {platform}"})
            continue
        unmet = [f"{flag} but {field} is empty" for flag, field in CONDITIONS
                 if rec.get(flag) and not str(rec.get(field) or "").strip()]
        if unmet:
            denied.append({"path": path, "reason": "; ".join(unmet)})
            continue
        ok += 1

    return {"records": len(records), "ok": ok, "fail": len(denied),
            "denied": denied, "warnings": warnings,
            "exit_code": 3 if denied else 0}


def gate(project: str, platform: str | None = None) -> int:
    report = check(project, platform)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return report["exit_code"]
