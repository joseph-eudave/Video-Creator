"""One-off patch (2026-12-07): QA stage (M7) after deliver, results feed the spot-check flag.

Run once on the PC, after apply_2026_12_07_audio_demos.py:
    tools\\.venv\\Scripts\\python.exe pipeline\\patches\\apply_2026_12_07_qa.py
Checks: loudness and true peak, black frames, long silences, long frozen picture, audio/video length,
layout warnings printed by lesson_scene, and (if faster-whisper is installed) narration vs script.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

QA_CLASS = '''class Qa(Stage):
    """Automatic QA on the master (pipeline/core/qa.py). Never blocks delivery; flags the spot-check."""
    name = "qa"

    def plan(self, ctx, L, lang):
        a = ctx.cfg.get("audio", {})
        q = ctx.cfg.get("qa", {})
        b = L.build_dir(lang)
        params = {"lufs": a.get("loudness_lufs", {}).get("shorts", -14), "tp": a.get("true_peak_dbfs", -1.5),
                  "asr": q.get("asr", True), "asr_min": q.get("asr_min", 0.8)}
        return params, [b / "master.mp4", L.script_file(lang)], [b / "qa.json"]

    def run(self, ctx, L, lang, log):
        from . import qa
        params, ins, outs = self.plan(ctx, L, lang)
        b = L.build_dir(lang)
        lines = [s["narration"] for s in L.script(lang)["segments"]]
        res = qa.run(ctx.ffmpeg(), ins[0], params["lufs"], params["tp"],
                     voice_wavs=_paced_wavs(L, lang) if params["asr"] else None, lines=lines, lang=lang,
                     visuals_log=b / "logs" / "visuals.log", asr_min=params["asr_min"])
        outs[0].write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
        for e in res["errors"]:
            log(f"QA: {e}")
        for w in res["warnings"]:
            log(f"QA note: {w}")
        if not res["asr_checked"] and params["asr"]:
            log("QA: narration not checked against the script (pip install faster-whisper to enable)")
        return {"ok": res["ok"], "errors": len(res["errors"])}


class Licence(Stage):'''

EDITS = [
    ('"deliver", "licence", "package"]', '"deliver", "qa", "licence", "package"]'),
    ('class Licence(Stage):', QA_CLASS),
    ('Deliver(), Licence(), Package())}', 'Deliver(), Qa(), Licence(), Package())}'),
    ('"needs_attention": (not checks.get("ok", True)) or bool(checks.get("review_flags")),',
     '"needs_attention": (not checks.get("ok", True)) or bool(checks.get("review_flags"))\n'
     '                                   or not _read_ok(L.build_dir(lang) / "qa.json"),'),
    ('class Package(Stage):',
     'def _read_ok(path: Path) -> bool:\n'
     '    """True when a QA file is missing or passed."""\n'
     '    try:\n'
     '        return bool(json.loads(path.read_text(encoding="utf-8")).get("ok", True))\n'
     '    except (OSError, json.JSONDecodeError):\n'
     '        return True\n\n\n'
     'class Package(Stage):'),
]

if __name__ == "__main__":
    p = ROOT / "pipeline" / "core" / "build.py"
    s = p.read_text(encoding="utf-8")
    for old, new in EDITS:
        if new in s:
            continue
        if s.count(old) != 1:
            sys.exit(f"STOP: anchor not found once: {old[:60]!r} - nothing changed")
        s = s.replace(old, new)
    compile(s, str(p), "exec")
    p.write_text(s, encoding="utf-8")
    import json
    cp = ROOT / "config" / "pipeline.json"
    c = json.loads(cp.read_text(encoding="utf-8"))
    c.setdefault("qa", {"asr": True, "asr_min": 0.8, "_doc": "ASR runs only if faster-whisper is installed"})
    cp.write_text(json.dumps(c, indent=2, ensure_ascii=False), encoding="utf-8")
    print("patched: build.py (stage qa)")
