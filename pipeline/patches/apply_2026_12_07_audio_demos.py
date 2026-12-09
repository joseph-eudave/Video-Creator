"""One-off patch (2026-12-07): audio demos + live visualizers wired into the pipeline.

Built in the cloud workspace while the PC was off; apply on the PC:
    tools\\.venv\\Scripts\\python.exe pipeline\\patches\\apply_2026_12_07_audio_demos.py
Every edit is anchored on exact text and the script stops (changing nothing) if an anchor is missing.
Adds: stage `demo` (voice -> demo -> pace -> timing ...), demo-aware timing, mix and visuals,
licence records for demos, Spanish writer keeps demo recipes.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

BUILD_EDITS = [
    ('''                  "fps": ctx.cfg["formats"].get("fps", 30), "quality": "h",''',
     '''                  "fps": _fps(ctx, L, lang), "quality": "h",'''),
    ('''"--fps", str(ctx.cfg["formats"].get("fps", 30)),''',
     '''"--fps", str(_fps(ctx, L, lang)),'''),
    ('STAGES = ["voice", "pace", "timing",', 'STAGES = ["voice", "demo", "pace", "timing", "music", "sfx",'),
    ('''class Pace(Stage):''', '''def _demo_dir(L: Lesson, lang: str) -> Path:
    return L.build_dir(lang) / "demo"


def _demo_segs(L: Lesson, lang: str) -> list[dict]:
    return [s for s in L.script(lang)["segments"] if s.get("demo")]


def _demo_wavs(L: Lesson, lang: str) -> list[Path]:
    return [_demo_dir(L, lang) / f"{s['id']}.wav" for s in _demo_segs(L, lang)]


def _fps(ctx, L: Lesson, lang: str) -> int:
    """Lessons with audio demos render at formats.fps_audio (60) so the visualizers react smoothly."""
    f = ctx.cfg["formats"]
    return int(f.get("fps_audio", 60)) if _demo_segs(L, lang) else int(f.get("fps", 30))


def _demo_meta(L: Lesson, lang: str) -> dict:
    out = {}
    for s in _demo_segs(L, lang):
        meta = json.loads((_demo_dir(L, lang) / f"{s['id']}.json").read_text(encoding="utf-8"))
        out[s["id"]] = {"seconds": meta["seconds"], "mode": s["demo"].get("mode", "after")}
    return out


class Demo(Stage):
    """Audio demos for music/audio lessons: each segment's `demo` recipe rendered to WAV
    (pipeline/sound/recipe.py: oscillators, noise, chords, FM, envelopes, filters, Pedalboard effects)."""
    name = "demo"

    def plan(self, ctx, L, lang):
        recipes = [[s["id"], s["demo"]] for s in _demo_segs(L, lang)]
        outs = []
        for w in _demo_wavs(L, lang):
            outs += [w, w.with_suffix(".json")]
        return {"recipes": recipes}, [config.ROOT / "pipeline" / "sound" / "recipe.py"], outs

    def run(self, ctx, L, lang, log):
        segs = _demo_segs(L, lang)
        if not segs:
            return {"demos": 0}
        try:
            import pedalboard  # noqa: F401
        except ImportError:
            uv = shutil.which("uv")
            if not uv:
                raise RuntimeError("audio demos need pedalboard: tools\\\\.venv\\\\Scripts\\\\python -m pip install pedalboard")
            log("installing pedalboard into the pipeline environment (one time)")
            subprocess.run([uv, "pip", "install", "--python", sys.executable, "pedalboard"], check=True)
        sys.path.insert(0, str(config.ROOT / "pipeline"))
        from sound import recipe as rcp
        info = {}
        for s in segs:
            m = rcp.render_to(s["demo"], _demo_dir(L, lang) / f"{s['id']}.wav", config.ROOT)
            info[s["id"]] = m["seconds"]
            log(f"{s['id']}: demo {m['seconds']:.2f}s")
        return {"demos": len(segs), "seconds": info}


class Music(Stage):
    """Background bed sized to the lesson: ACE-Step 1.5 on the GPU (engines.music), falling back to the
    procedural pad (pipeline/sound/pad.py) when ACE-Step is missing or fails. mood 'none' = no music."""
    name, gpu = "music", True

    def _mood(self, ctx, L):
        return (L.spec.get("variation") or {}).get("music_mood") or ctx.cfg.get("audio", {}).get("music_mood", "curious")

    def plan(self, ctx, L, lang):
        b = L.build_dir(lang)
        m = ctx.cfg["engines"].get("music", {})
        params = {"engine": m.get("default", "pad"), "mood": self._mood(ctx, L),
                  "seed": int(hashlib.sha256(L.id.encode()).hexdigest()[:6], 16)}
        outs = [] if params["mood"] == "none" else [b / "music.wav"]
        return params, [b / "timing.json"], outs

    def run(self, ctx, L, lang, log):
        params, _, outs = self.plan(ctx, L, lang)
        if not outs:
            (L.build_dir(lang) / "music.wav").unlink(missing_ok=True)
            return {"music": "none"}
        total = json.loads((L.build_dir(lang) / "timing.json").read_text(encoding="utf-8"))["total_s"]
        sys.path.insert(0, str(config.ROOT / "pipeline"))
        if params["engine"].startswith("ace-step"):
            try:
                return self._acestep(ctx, params, total + 1.0, outs[0], log)
            except Exception as e:                                  # noqa: BLE001
                log(f"ACE-Step failed, using the procedural pad: {str(e).splitlines()[0][:200]}")
        from sound import pad
        meta = pad.render_to(outs[0], total + 1.0, params["mood"] if params["mood"] in pad.MOODS else "curious",
                             params["seed"] % 1000)
        log(f"music: pad, {params['mood']}, {meta['seconds']}s")
        return meta

    def _acestep(self, ctx, params, seconds, out, log):
        a = ctx.cfg["engines"]["music"].get("ace-step-1.5", {})
        root = config.local(a.get("root", "F:/projects/ACE-Step-1.5"))
        uv = shutil.which("uv")
        if not (root and root.exists() and uv):
            raise RuntimeError(f"ACE-Step checkout not found at {root} (or uv missing)")
        caption = a.get("captions", {}).get(params["mood"], f"{params['mood']} instrumental background music, "
                                            "soft, unobtrusive, no vocals, for an educational video")
        cmd = [uv, "run", "--project", str(root), "python", str(config.ROOT / "pipeline" / "engines" / "acestep_bed.py"),
               "--root", str(root), "--caption", caption, "--duration", f"{seconds:.1f}",
               "--seed", str(params["seed"] % 100000), "--out", str(out)]
        _stream(cmd, log, cwd=root)
        log(f"music: ACE-Step, {params['mood']}, {seconds:.0f}s")
        return {"engine": "ace-step-1.5", "mood": params["mood"], "seconds": seconds}


class Sfx(Stage):
    """One-shot transition effects at beat changes: library/sfx/<kind>*.wav first, else procedural."""
    name = "sfx"

    def plan(self, ctx, L, lang):
        b = L.build_dir(lang)
        sc = ctx.cfg.get("audio", {}).get("sfx", {"transitions": "whoosh", "rel_db": -14})
        return {"sfx": sc}, [b / "timing.json"], [b / "sfx.json"]

    def run(self, ctx, L, lang, log):
        params, ins, outs = self.plan(ctx, L, lang)
        kind = params["sfx"].get("transitions")
        timing = json.loads(ins[0].read_text(encoding="utf-8"))
        items = []
        if kind and kind != "none":
            lib = sorted((config.ROOT / "library" / "sfx").glob(f"{kind}*.wav"))
            if lib:
                path = lib[int(hashlib.sha256(L.id.encode()).hexdigest()[:4], 16) % len(lib)]
            else:
                sys.path.insert(0, str(config.ROOT / "pipeline"))
                from sound import sfx as proc
                path = L.build_dir(lang) / "sfx" / f"{kind}.wav"
                proc.render_to(kind, path)
            for s in timing["segments"][1:]:
                items.append({"path": str(path), "at_s": round(max(0.0, s["start_s"] - 0.25), 3),
                              "rel_db": float(params["sfx"].get("rel_db", -14))})
        outs[0].write_text(json.dumps(items, indent=1), encoding="utf-8")
        log(f"sfx: {len(items)} x {kind}")
        return {"count": len(items)}


def _bed_and_sfx(ctx, L: Lesson, lang: str) -> dict:
    b = L.build_dir(lang)
    sfx = json.loads((b / "sfx.json").read_text(encoding="utf-8")) if (b / "sfx.json").exists() else []
    return {"music": b / "music.wav" if (b / "music.wav").exists() else None,
            "music_rel_db": ctx.cfg.get("audio", {}).get("music_rel_db", -20), "sfx": sfx}


class Pace(Stage):'''),
    ('''        return params, _paced_wavs(L, lang), [L.build_dir(lang) / "timing.json"]''',
     '''        params["demos"] = [[s["id"], s["demo"].get("mode", "after")] for s in _demo_segs(L, lang)]
        return params, _paced_wavs(L, lang) + _demo_wavs(L, lang), [L.build_dir(lang) / "timing.json"]'''),
    ('''        t = audio.fit(ctx.ffmpeg(), L.script(lang)["segments"], _paced_dir(L, lang))''',
     '''        t = audio.fit(ctx.ffmpeg(), L.script(lang)["segments"], _paced_dir(L, lang), _demo_meta(L, lang))'''),
    ('''        inputs = [f, L.script_file(lang), L.build_dir(lang) / "timing.json"]''',
     '''        inputs = [f, L.script_file(lang), L.build_dir(lang) / "timing.json", *_demo_wavs(L, lang),
                  config.ROOT / "pipeline" / "visuals" / "live.py"]'''),
    ('''VC_ORIENTATION=self._spec(L)[2], VC_VARIATION=json.dumps(L.spec.get("variation", {})))''',
     '''VC_ORIENTATION=self._spec(L)[2], VC_VARIATION=json.dumps(L.spec.get("variation", {})),
                   VC_DEMO_DIR=str(_demo_dir(L, lang)))'''),
    ('''        return params, [b / "render.mp4", b / "timing.json", *_paced_wavs(L, lang)], [b / "master.mp4"]''',
     '''        params["music_rel_db"] = ctx.cfg.get("audio", {}).get("music_rel_db", -20)
        return params, [b / "render.mp4", b / "timing.json", *_paced_wavs(L, lang), *_demo_wavs(L, lang),
                        b / "music.wav", b / "sfx.json"], [b / "master.mp4"]'''),
    ('''lufs=params["lufs"], true_peak=params["true_peak"], log=log)''',
     '''lufs=params["lufs"], true_peak=params["true_peak"], log=log,
                         demo_dir=_demo_dir(L, lang), **_bed_and_sfx(ctx, L, lang))'''),
    ('''        for extra in L.spec.get("licences", []):''',
     '''        for w in _demo_wavs(L, lang):
            recs.append({"path": str(w.relative_to(L.dir)), "licence": "own-synthesis",
                         "source_url": "pipeline/sound/recipe.py", "commercial_ok": True, "engine": "numpy+pedalboard",
                         "note": "synthesised by our code; Pedalboard (GPLv3) is a tool, its licence does not cover output audio"})
        mjson = L.build_dir(lang) / ".stamps" / "music.json"
        if (L.build_dir(lang) / "music.wav").exists():
            eng = json.loads(mjson.read_text(encoding="utf-8")).get("info", {}).get("engine", "pad") if mjson.exists() else "pad"
            recs.append({"path": "build/" + lang + "/music.wav", "commercial_ok": True, "engine": eng,
                         "licence": "MIT" if eng.startswith("ace-step") else "own-synthesis",
                         "source_url": "https://github.com/ace-step/ACE-Step-1.5" if eng.startswith("ace-step")
                         else "pipeline/sound/pad.py"})
        sj = L.build_dir(lang) / "sfx.json"
        for p_ in sorted({x["path"] for x in (json.loads(sj.read_text(encoding="utf-8")) if sj.exists() else [])}):
            own = "/library/" not in p_.replace(chr(92), "/")
            recs.append({"path": p_, "commercial_ok": True, "licence": "own-synthesis" if own else "royalty-free-library",
                         "source_url": "pipeline/sound/sfx.py" if own else "library/LICENCE.json"})
        for extra in L.spec.get("licences", []):'''),
]

BUILD_EDITS.append(('''STAGE_OBJS = {s.name: s for s in (Voice(), Pace(), Timing(),''',
                    '''STAGE_OBJS = {s.name: s for s in (Voice(), Demo(), Pace(), Timing(), Music(), Sfx(),'''))

PROMPT_EDITS = [
    ('''(translate only their text and labels; keep expr, tex and values)''',
     '''(translate only their text and labels; keep expr, tex, values and every "demo" recipe exactly)'''),
]


def patch(path: Path, edits: list[tuple[str, str]]) -> str:
    s = path.read_text(encoding="utf-8")
    for old, new in edits:
        if new in s or (new.split("\n")[0] in s and old not in s):
            continue                                  # already applied
        if s.count(old) != 1:
            sys.exit(f"STOP: anchor not found once in {path.name}: {old[:70]!r} - nothing changed")
        s = s.replace(old, new)
    return s


def main():
    build = ROOT / "pipeline" / "core" / "build.py"
    prompts = ROOT / "pipeline" / "brain" / "prompts.py"
    new_build = patch(build, BUILD_EDITS)
    new_prompts = patch(prompts, PROMPT_EDITS)
    if "\nimport hashlib\n" not in new_build:
        new_build = new_build.replace("import json\n", "import hashlib\nimport json\n", 1)
    if "\nimport sys\n" not in new_build:
        new_build = new_build.replace("import subprocess\n", "import subprocess\nimport sys\n", 1)
    compile(new_build, str(build), "exec")
    compile(new_prompts, str(prompts), "exec")
    build.write_text(new_build, encoding="utf-8")
    import json
    cfgp = ROOT / "config" / "pipeline.json"
    cfg = json.loads(cfgp.read_text(encoding="utf-8"))
    cfg["formats"].setdefault("fps_audio", 60)
    cfg.setdefault("audio", {}).setdefault("music_rel_db", -20)
    cfg["audio"].setdefault("sfx", {"transitions": "whoosh", "rel_db": -14,
                                    "_doc": "whoosh | rise | click | pop | impact | none; library/sfx/<kind>*.wav first"})
    m = cfg["engines"].setdefault("music", {})
    m.setdefault("pad", {"licence": "own-synthesis", "_doc": "procedural fallback (pipeline/sound/pad.py), no GPU"})
    m.setdefault("ace-step-1.5", {})
    m["ace-step-1.5"].setdefault("root", "F:/projects/ACE-Step-1.5")
    m["ace-step-1.5"].setdefault("captions", {
        "curious": "light curious instrumental, soft plucked synths and warm pads, 84 bpm, unobtrusive, no vocals",
        "uplifting": "uplifting instrumental, gentle piano and soft strings, 96 bpm, positive, no vocals",
        "focused": "minimal focused ambient instrumental, soft pulses, 76 bpm, no vocals",
        "calm": "calm ambient instrumental, warm pads, 68 bpm, no vocals"})
    cfgp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    prompts.write_text(new_prompts, encoding="utf-8")
    print("patched: build.py (stage demo), prompts.py")


if __name__ == "__main__":
    main()
