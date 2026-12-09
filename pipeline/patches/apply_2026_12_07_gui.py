"""One-off patch (2026-12-07): options the GUI passes to `vc new` (--lang, --profile, --target-s).

Run once on the PC:  tools\\.venv\\Scripts\\python.exe pipeline\\patches\\apply_2026_12_07_gui.py
Stops without changing anything if an anchor is missing; safe to run twice.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

VC = [
    ('    nw.add_argument("--note")\n',
     '    nw.add_argument("--note")\n'
     '    nw.add_argument("--lang", nargs="+", help="languages for this topic (default: config)")\n'
     '    nw.add_argument("--profile", nargs="+", help="platform profiles (default: config)")\n'
     '    nw.add_argument("--target-s", type=int, help="target seconds per lesson (GUI length preset)")\n'),
    ('    c = sub.add_parser("check", help="run the script rules on every lesson")\n',
     '    pb = sub.add_parser("publish", help="schedule approved videos in Postiz (pipeline/publish/postiz.py)")\n'
     '    pb.add_argument("--integrations", action="store_true", help="list the channels connected in Postiz")\n'
     '    pb.add_argument("--dry-run", action="store_true")\n'
     '    th = sub.add_parser("thumbs", help="make thumbnails with local ComfyUI (pipeline/publish/thumbs.py)")\n'
     '    th.add_argument("--topic")\n'
     '    th.add_argument("--force", action="store_true")\n'
     '    th.add_argument("--engine", choices=["ming-image-0.2", "minimax-h3-image"])\n'
     '    c = sub.add_parser("check", help="run the script rules on every lesson")\n'),
    ('"new": cmd_new}[a.cmd](a)', '"new": cmd_new, "publish": cmd_publish, "thumbs": cmd_thumbs}[a.cmd](a)'),
    ('def main(argv=None) -> int:',
     'def cmd_publish(a) -> int:\n'
     '    from publish import postiz\n'
     '    return postiz.main(([\"--integrations\"] if a.integrations else []) + ([\"--dry-run\"] if a.dry_run else []))\n\n\n'
     'def cmd_thumbs(a) -> int:\n'
     '    from publish import thumbs\n'
     '    return thumbs.run(a.topic, a.force, a.engine)\n\n\n'
     'def main(argv=None) -> int:'),
    ('writer.plan_topic(cfg, a.topic, slug=slug, lessons=a.lessons, note=a.note or None)',
     'writer.plan_topic(cfg, a.topic, slug=slug, lessons=a.lessons, note=a.note or None,\n'
     '                          profiles=a.profile, languages=a.lang, target_s=a.target_s)'),
]
WRITER = [
    ('        if cfg.get("accuracy", {}).get("fact_check", True):\n',
     '        if True:  # owner rule 2026-12-07: every topic is fact-checked; there is no switch\n'),
    ('            if rv.get("sources"):\n'
     '                script["sources"] = list(dict.fromkeys(script.get("sources", []) + rv["sources"]))[:5]\n',
     '            if rv.get("sources"):\n'
     '                script["sources"] = list(dict.fromkeys(script.get("sources", []) + rv["sources"]))[:5]\n'
     '            # on-screen citation for specific facts (numbers, dates) the checker confirmed\n'
     '            if cfg.get("accuracy", {}).get("on_screen_citations", True):\n'
     '                segs = {x["id"]: x for x in script.get("segments", [])}\n'
     '                for c in rv.get("claims", []):\n'
     '                    sg = segs.get(c.get("segment"))\n'
     '                    if sg and c.get("verdict") == "correct" and c.get("cite") and any(ch.isdigit() for ch in str(c.get("claim"))):\n'
     '                        sg.setdefault("cite", str(c["cite"])[:60])\n'),
    ('profiles: list[str] | None = None, note: str | None = None,\n               log=print) -> Path:',
     'profiles: list[str] | None = None, note: str | None = None,\n'
     '               languages: list[str] | None = None, target_s: int | None = None, log=print) -> Path:'),
    ('"series": None, "languages": cfg.get("languages", ["en"]),',
     '"series": None, "languages": languages or cfg.get("languages", ["en"]),'),
    ('    lo, target, hi = length_window(cfg, topic["profiles"])\n',
     '    lo, target, hi = length_window(cfg, topic["profiles"])\n'
     '    if target_s:                                   # GUI length preset, kept inside the platform window\n'
     '        target = min(max(int(target_s), lo), hi) if lo <= hi else int(target_s)\n'),
]


def patch(path, edits):
    s = path.read_text(encoding="utf-8")
    for old, new in edits:
        if new in s:
            continue
        if s.count(old) != 1:
            sys.exit(f"STOP: anchor not found once in {path.name}: {old[:60]!r} - nothing changed")
        s = s.replace(old, new)
    compile(s, str(path), "exec")
    return s


PROMPTS = [
    ('"verdict": "correct|wrong|uncertain", "fix": "..."}}',
     '"verdict": "correct|wrong|uncertain", "fix": "...", "cite": "short source label, e.g. NASA, 2023"}}'),
    ('"visual": {{"type": "statement", "text": "..."}}, "duration_s": 6}}],',
     '"visual": {{"type": "statement", "text": "..."}}, "duration_s": 6,\n'
     '                   "cite": "only when the line states a specific fact, number or date: short source, e.g. NASA, 2023; else omit"}}],'),
]


LICENCE = [  # MiniMax H3 Image: blocked until the owner reads its licence and removes this line
    ('    "research*", "personal-use*", "unknown", "unread", "editorial*",\n',
     '    "research*", "personal-use*", "unknown", "unread", "editorial*",\n'
     '    "minimax-h3*",                                             # H3 Image: owner must confirm licence first\n'),
]
# optional: packaging asks the writer for a thumbnail scene + 2-5 word title (skipped if the anchor differs)
PACKAGING = ('"hashtags": ["2-3 specific tags, no #fyp"]}},',
             '"hashtags": ["2-3 specific tags, no #fyp"],\n'
             '   "thumbnail_text": "2-5 word title for the thumbnail, same language as the video",\n'
             '   "thumbnail_prompt": "one visual scene for the thumbnail background, concrete subject, no text"}},')


if __name__ == "__main__":
    v, w = ROOT / "pipeline" / "vc.py", ROOT / "pipeline" / "brain" / "writer.py"
    pr = ROOT / "pipeline" / "brain" / "prompts.py"
    lc = ROOT / "pipeline" / "licence.py"
    nv, nw, npr, nlc = patch(v, VC), patch(w, WRITER), patch(pr, PROMPTS), patch(lc, LICENCE)
    if PACKAGING[1] not in npr and npr.count(PACKAGING[0]) == 1:
        npr = npr.replace(*PACKAGING)
        compile(npr, str(pr), "exec")
    elif PACKAGING[1] not in npr:
        print("note: packaging prompt anchor not found; thumbnails will use the video title instead")
    v.write_text(nv, encoding="utf-8")
    w.write_text(nw, encoding="utf-8")
    pr.write_text(npr, encoding="utf-8")
    lc.write_text(nlc, encoding="utf-8")
    import json
    cp = ROOT / "config" / "pipeline.json"
    c = json.loads(cp.read_text(encoding="utf-8"))
    pub = c.setdefault("publishing", {})
    pub.setdefault("postiz", {
        "_doc": "owner choice 2026-12-07. API key: environment variable POSTIZ_API_KEY (never stored here). "
                "Fill accounts with ids from `vc publish --integrations`.",
        "base_url": "http://localhost:4007/api/public/v1",
        "_base_url_note": "self-hosted (owner choice 2026-12-07), official docker-compose on this PC. "
                          "Postiz Cloud would be https://api.postiz.com/public/v1",
        "utc_offset": "-06:00",
        "accounts": {"youtube": {"en": None}, "tiktok": {"en": None, "es": None}, "instagram": {"en": None}},
        "slots": {"youtube": ["18:30"], "tiktok": ["19:15"], "instagram": ["20:00"]}})
    c.setdefault("engines", {}).setdefault("thumbnails", {
        "_doc": "owner choice 2026-12-07: local ComfyUI. Export each workflow with 'Export (API)' into config/comfy/ "
                "and type {{prompt}} {{negative}} {{width}} {{height}} where those values go. See config/comfy/README.txt.",
        "engine": "ming-image-0.2",
        "comfyui_url": "http://127.0.0.1:8188",
        "workflows": {"ming-image-0.2": "config/comfy/ming_image_api.json",
                      "minimax-h3-image": "config/comfy/minimax_h3_image_api.json"},
        "variants": 3, "model_text": True, "size": [1280, 720], "accent": "#FF9F1C"})
    pub["enabled"] = True
    pub["phase"] = "postiz"
    cp.write_text(json.dumps(c, indent=2, ensure_ascii=False), encoding="utf-8")
    print("patched: vc.py (new --lang --profile --target-s), writer.py (fact-check always, citations), prompts.py")
