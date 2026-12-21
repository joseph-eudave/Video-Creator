"""Why does a video show text instead of animation? One report per lesson, and the two gates the build uses.

`vc visuals-report <topic> [--lesson ID]` lists, per segment: the beat the script asked for, whether it is
text-only, and whether the render fell back to text (and why). It also shows which brain wrote the script,
whether its checks passed and the animation style. The build gates:
  before_render  stops a script whose pictures break its style (or has segments with no picture at all)
  after_render   stops a render where any beat fell back to text (engines.visuals.max_fallbacks, default 0)
"""

from __future__ import annotations

import json
import re
from pathlib import Path

try:
    from . import styles, visual_gate
except ImportError:
    import styles
    import visual_gate

LOG_LINE = re.compile(r"\[lesson_scene\] (s\d+): beat (\S+) failed \((.*)\); showing a statement instead")


class VisualsBlocked(RuntimeError):
    pass


def _vis(cfg: dict) -> dict:
    return (cfg or {}).get("engines", {}).get("visuals", {})


def style_of(cfg: dict, script: dict, lesson_spec: dict | None = None, topic: dict | None = None) -> dict | None:
    """The style a script was written for: the script's own record, then the lesson plan, then the topic.
    None for scripts written before styles existed."""
    sid = (script.get("animation_style") or ((lesson_spec or {}).get("visuals") or {}).get("style")
           or (topic or {}).get("animation_style"))
    return styles.resolve(cfg, sid) if sid else None


def fallbacks(build_dir: Path, name: str | None = None) -> list[dict]:
    """Beats that fell back to text in the last render: the scene's record, else the visuals log."""
    out = []
    for f in sorted((build_dir / "logs").glob(f"fallbacks-{name or '*'}.json")):
        try:
            out += json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    if out:
        return out
    log = build_dir / "logs" / "visuals.log"
    if log.exists():
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
        # The stage log is appended to on every run, each run under a "==== <date>" header: only the last run
        # counts, else beats that failed in an old render block a clean re-render (Topic 1 EN, 2026-12-19).
        heads = [i for i, line in enumerate(lines) if line.startswith("==== ")]
        for line in lines[heads[-1] if heads else 0:]:
            m = LOG_LINE.search(line)
            if m:
                out.append({"id": m.group(1), "type": m.group(2), "why": m.group(3)})
    return out


def before_render(cfg: dict, script: dict, lesson_spec: dict | None = None, topic: dict | None = None) -> list[str]:
    """Errors that stop the visuals stage before Manim starts. Empty list = go."""
    errs = [f"{s.get('id')}: no visual beat" for s in script.get("segments", []) if not s.get("visual")]
    try:
        st = style_of(cfg, script, lesson_spec, topic)
    except styles.StyleError as e:
        return errs + [str(e)]
    if st is not None:
        errs += [e for e in visual_gate.check(script, st) if e not in errs]
    return errs


def after_render(cfg: dict, build_dir: Path, name: str | None = None) -> tuple[list[dict], bool]:
    """(fallbacks, blocked). Blocked when more beats fell back than engines.visuals.max_fallbacks allows."""
    fb = fallbacks(build_dir, name)
    return fb, len(fb) > int(_vis(cfg).get("max_fallbacks", 0))


def explain(fb: list[dict]) -> str:
    return "; ".join(f"{x['id']} {x.get('type') or 'no visual'}: {x.get('why', '')[:120]}" for x in fb)


def lesson_report(cfg: dict, ldir: Path, lang: str, topic: dict | None = None, lesson_spec: dict | None = None) -> dict:
    f = ldir / f"script.{lang}.json"
    if not f.exists():
        return {"lesson": ldir.name, "lang": lang, "error": "no script yet"}
    script = json.loads(f.read_text(encoding="utf-8-sig"))
    fb = {x["id"]: x for x in fallbacks(ldir / "build" / lang)}
    rows = []
    for s in script.get("segments", []):
        b = s.get("visual") if isinstance(s.get("visual"), dict) else None
        t = b.get("type") if b else None
        rows.append({"id": s.get("id"), "planned": t or "(none)", "text_only": t in styles.TEXT_ONLY or t is None,
                     "fell_back": s.get("id") in fb, "why": fb.get(s.get("id"), {}).get("why", "")})
    try:
        st = style_of(cfg, script, lesson_spec, topic)
        gate = visual_gate.check(script, st)
        sname = st["id"] if st else "(none recorded)"
    except styles.StyleError as e:
        gate, sname = [str(e)], script.get("animation_style") or "?"
    checks = script.get("checks") or {}
    shown_text = sum(1 for r in rows if r["text_only"] or r["fell_back"])
    return {"lesson": ldir.name, "lang": lang, "written_by": script.get("written_by"), "style": sname,
            "checks_ok": checks.get("ok"), "check_errors": len(checks.get("errors") or []),
            "segments": rows, "text_on_screen": shown_text, "total": len(rows), "gate": gate,
            "rendered": (ldir / "build" / lang / "render.mp4").exists()}


def topic_report(cfg: dict, tdir: Path, lesson: str | None = None, langs: list[str] | None = None) -> list[dict]:
    topic = json.loads((tdir / "topic.json").read_text(encoding="utf-8-sig")) if (tdir / "topic.json").exists() else {}
    plan = json.loads((tdir / "plan.json").read_text(encoding="utf-8-sig")) if (tdir / "plan.json").exists() else {}
    specs = {x.get("id"): x for x in plan.get("lessons", [])}
    out = []
    for ldir in sorted(p for p in (tdir / "lessons").glob("*") if p.is_dir()):
        if lesson and lesson not in ldir.name:
            continue
        for lang in langs or topic.get("languages") or ["en"]:
            out.append(lesson_report(cfg, ldir, lang, topic, specs.get(ldir.name)))
    return out


def render_text(reports: list[dict]) -> str:
    lines = []
    for r in reports:
        if r.get("error"):
            lines.append(f"{r['lesson']} [{r['lang']}]: {r['error']}")
            continue
        lines.append(f"{r['lesson']} [{r['lang']}]  style {r['style']}  written by {r['written_by']}  "
                     f"checks {'passed' if r['checks_ok'] else 'FAILED (' + str(r['check_errors']) + ')'}  "
                     f"text on screen {r['text_on_screen']}/{r['total']}")
        for s in r["segments"]:
            mark = "FELL BACK TO TEXT" if s["fell_back"] else ("text only" if s["text_only"] else "animated")
            lines.append(f"  {s['id']}: {s['planned']:<12} {mark}" + (f"  ({s['why'][:100]})" if s["why"] else ""))
        for g in r["gate"]:
            lines.append(f"  ! {g}")
    return "\n".join(lines)
