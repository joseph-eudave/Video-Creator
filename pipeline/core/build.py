"""Build a topic: every lesson x language through voice -> timing -> visuals -> assemble
-> deliver -> licence.

Layout
  topics/<topic>/topic.json                      languages, platform profiles
  topics/<topic>/plan.json                       lessons[] (id, objective, visuals)
  topics/<topic>/lessons/<id>/script.<lang>.json
  topics/<topic>/lessons/<id>/scene.py           (Manim; reads VC_SCRIPT, VC_TIMING)
  topics/<topic>/lessons/<id>/voice/<lang>/      sNN.wav + voice-manifest.json
  topics/<topic>/lessons/<id>/build/<lang>/      timing.json, render.mp4, master.mp4, logs/, .stamps/
  topics/<topic>/out/<id>-<lang>.mp4 + report.json

Stages run stage-major (all voice first, then all timing, ...), which batches GPU work by
model. A failure stops that lesson x language and the run continues with the rest.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path

from . import audio, brand, cache, config, encode, owner_input, publish_state, segclips, shorts
from .gpulock import gpu_lock

sys.path.insert(0, str(config.ROOT / "pipeline"))
import licence as licence_gate  # noqa: E402

STAGES = ["voice", "clean", "demo", "pace", "timing", "music", "sfx", "visuals", "assemble", "landscape", "edit", "deliver", "qa",
          "licence", "package"]

DRAMA3_SOURCE = "https://huggingface.co/Jmica/Drama-3-GGUF/blob/main/LICENSE"


# ----------------------------------------------------------------------------- model
@dataclass
class Lesson:
    id: str
    dir: Path
    spec: dict

    def script_file(self, lang: str) -> Path:
        return self.dir / f"script.{lang}.json"

    def script(self, lang: str) -> dict:
        f = self.script_file(lang)
        if not f.exists():
            raise FileNotFoundError(f"no {lang} script yet ({f.name}): writing it failed or never ran; "
                                    "Resume (vc resume) writes the missing scripts and keeps everything already made")
        return json.loads(f.read_text(encoding="utf-8-sig"))

    def voice_dir(self, lang: str) -> Path:
        return self.dir / "voice" / lang

    def build_dir(self, lang: str) -> Path:
        return self.dir / "build" / lang


@dataclass
class Ctx:
    cfg: dict
    topic_dir: Path
    topic: dict
    langs: list[str]
    force: bool = False
    dry_run: bool = False
    report: dict = field(default_factory=dict)

    @property
    def out_dir(self) -> Path:
        return self.topic_dir / "out"

    def ffmpeg(self) -> str:
        return config.ffmpeg(self.cfg)


def load_topic(topic_dir: Path) -> tuple[dict, list[Lesson]]:
    topic = json.loads((topic_dir / "topic.json").read_text(encoding="utf-8-sig"))
    plan = json.loads((topic_dir / "plan.json").read_text(encoding="utf-8-sig"))
    lessons = [Lesson(l["id"], topic_dir / "lessons" / l["id"], l) for l in plan["lessons"]]
    return topic, lessons


# ----------------------------------------------------------------------------- stages
def _seg_wavs(L: Lesson, lang: str) -> list[Path]:
    """Raw voice takes, as the engine made them."""
    return [L.voice_dir(lang) / f"{s['id']}.wav" for s in L.script(lang)["segments"]]


def voice_clean_cfg(cfg: dict) -> dict:
    """audio.voice_clean with defaults: off, Resemble Enhance's denoiser, full strength, on the CPU."""
    c = cfg.get("audio", {}).get("voice_clean", {}) or {}
    dev = c.get("device", "cpu")
    try:
        strength = max(0.0, min(1.0, float(c.get("strength", 1.0))))
    except (TypeError, ValueError):
        strength = 1.0
    return {"enabled": bool(c.get("enabled", False)), "engine": c.get("engine", "resemble-denoise"),
            "strength": round(strength, 2), "device": dev if dev in ("cpu", "cuda") else "cpu"}


def _clean_wavs(L: Lesson, lang: str) -> list[Path]:
    """Takes after voice cleanup (build/<lang>/voice-clean); the raw takes stay as the engine made them."""
    return [L.build_dir(lang) / "voice-clean" / f"{s['id']}.wav" for s in L.script(lang)["segments"]]


def _voice_takes(ctx, L: Lesson, lang: str) -> list[Path]:
    """What pacing reads: the cleaned takes when audio.voice_clean is on, else the raw ones."""
    return _clean_wavs(L, lang) if voice_clean_cfg(ctx.cfg)["enabled"] else _seg_wavs(L, lang)


def _paced_dir(L: Lesson, lang: str) -> Path:
    return L.build_dir(lang) / "voice"


def _paced_wavs(L: Lesson, lang: str) -> list[Path]:
    """Takes after pause tightening and tempo: what timing and the mix use."""
    return [_paced_dir(L, lang) / f"{s['id']}.wav" for s in L.script(lang)["segments"]]


def _drama3(ctx: Ctx) -> dict:
    return ctx.cfg["engines"]["voice"]["drama3"]


def anchor_path(cfg: dict, lang: str) -> Path:
    """The narrator every line of lang is cloned from (its transcript is the .txt beside it): the one chosen in
    engines.voice.narrator.<lang> (core/narrators.py, NARRATOR_GUIDE.md), else the channel anchor.wav."""
    from . import narrators
    return narrators.path(cfg, lang)


def _model_key(m: str | None) -> str | None:
    """The model as the voice cache sees it: a file's name, or a hub id, never the folder it sits in, so
    moving the models folder or using the other PC doesn't re-voice every lesson."""
    if not m:
        return m
    s = str(m).replace("\\", "/")
    return s.rsplit("/", 1)[-1] if s.lower().endswith((".gguf", ".safetensors", ".bin", ".pt")) or "{" in s or ":" in s else s


def _anchor(ctx: Ctx, lang: str, L: Lesson | None = None) -> Path:
    """The lesson's own narrator when the editor set one for this video (core/editor.py), else the channel's."""
    if L is not None:
        from . import editor
        own = editor.voice_override(L.dir, lang)
        if own is not None:
            return own
    return anchor_path(ctx.cfg, lang)


def voice_languages(cfg: dict) -> list[dict]:
    """Languages a topic could use, each with whether its narrator voice exists yet. A language without one
    needs a narrator chosen for every language (core/narrators.py everywhere()), or `vc narrator --lang xx --candidates 5`
    and `--pick N` first."""
    v = cfg.get("engines", {}).get("voice", {})
    codes = list(dict.fromkeys([*cfg.get("languages", []), *(v.get("qwen3-tts", {}).get("languages") or {})]))
    out = []
    for c in codes:
        try:
            a = anchor_path(cfg, c)
        except RuntimeError:                      # a chosen narrator whose files are missing
            out.append({"code": c, "ready": False})
            continue
        out.append({"code": c, "ready": a.exists() and a.with_suffix(".txt").exists()})
    return out


class Stage:
    name = ""
    gpu = False

    def plan(self, ctx: Ctx, L: Lesson, lang: str) -> tuple[dict, list[Path], list[Path]]:
        raise NotImplementedError

    def run(self, ctx: Ctx, L: Lesson, lang: str, log) -> dict:
        raise NotImplementedError


VOICE_SOURCES = {"drama3": DRAMA3_SOURCE, "qwen3-tts": "https://github.com/QwenLM/Qwen3-TTS/blob/main/LICENSE"}


def _voice_engine(ctx: Ctx, name: str | None = None) -> tuple[str, dict]:
    """(engine name, its config) from engines.voice; name None = engines.voice.default."""
    v = ctx.cfg["engines"]["voice"]
    name = name or v.get("default", "drama3")
    if name not in v or not isinstance(v[name], dict):
        raise RuntimeError(f"engines.voice.{name} is not configured")
    return name, v[name]


def _model_ref(m: str) -> str:
    """A local model folder when it exists on this PC, else the name as given (a Hugging Face repo id)."""
    lp = config.local(m)
    return str(lp) if lp and lp.exists() else str(m)


def _sampling(d: dict, lang: str) -> dict:
    """An engine's sampling settings with the per-language overrides applied (keys starting with _ are notes)."""
    smp = {k: v for k, v in (d.get("sampling") or {}).items() if not k.startswith("_")}
    smp.update({k: v for k, v in ((d.get("sampling_by_lang") or {}).get(lang) or {}).items() if not k.startswith("_")})
    return smp


def _context_plan(segments: list[dict], lines: int, max_chars: int) -> dict[str, list[str]]:
    """For each line, the lines just before it that Drama 3 hears as earlier takes (oldest first), so the
    narrator's tone carries from line to line. At most `lines` of them and `max_chars` characters together
    (about 15 characters a second of speech), which keeps the prompt inside the model's context."""
    plan, said = {}, []
    for s in segments:
        text = (s.get("narration") or "").strip()
        if not text:
            continue
        prev, size = [], 0
        for sid, t in reversed(said[-lines:] if lines > 0 else []):
            if size + len(t) > max_chars:
                break
            prev.insert(0, sid)
            size += len(t)
        plan[s["id"]] = prev
        said.append((s["id"], text))
    return plan


def _expert_cache(d: dict) -> dict | None:
    """Drama 3 GPU expert cache (engines.voice.drama3.expert_cache): None when off, else {"slots", "pin"}."""
    e = d.get("expert_cache") or {}
    if not e.get("enabled"):
        return None
    return {"slots": max(8, min(256, int(e.get("slots", 8)))), "pin": bool(e.get("pin", True))}


def _voice_context(d: dict) -> dict:
    """engines.voice.drama3.context with defaults: 2 earlier lines, 300 characters; lines 0 turns it off."""
    c = {k: v for k, v in (d.get("context") or {}).items() if not k.startswith("_")}
    return {"lines": int(c.get("lines", 2)), "max_chars": int(c.get("max_chars", 300))}


class Voice(Stage):
    """Narration, one WAV per segment, cloned from the channel's anchor voice for that language.
    engines.voice.default (Drama 3 on Windows) makes the takes; when it fails and engines.voice.fallback names
    another engine (Qwen3-TTS), that engine makes the lines still missing. Each line is then checked by ASR
    and re-voiced if it doesn't say its text."""
    name, gpu = "voice", True

    def plan(self, ctx, L, lang):
        name, d = _voice_engine(ctx)
        segs = L.script(lang)["segments"]
        params = {"engine": name, "model": _model_key(d.get("model")), "seed": d.get("seed", 123),
                  "sampling": _sampling(d, lang), "lines": [[s["id"], s["narration"].strip()] for s in segs]}
        if name == "drama3":
            params["cpu_expert_layers"] = d.get("cpu_expert_layers", 40)
            params["context"] = _voice_context(d)
            ec = _expert_cache(d)
            if ec:
                params["expert_cache"] = ec
        fb = ctx.cfg["engines"]["voice"].get("fallback")
        if fb:
            params["fallback"] = fb
        anchor = _anchor(ctx, lang, L)
        return params, [anchor, anchor.with_suffix(".txt")], _seg_wavs(L, lang) + [L.build_dir(lang) / "voice-engine.json"]

    def run(self, ctx, L, lang, log):
        name, d = _voice_engine(ctx)
        seed = int(d.get("seed", 123))
        st = self._take(ctx, L, lang, log, seed)
        out = {"engine": st.get("engine", name), "generated": st.get("generated", []),
               "anchor_created": st.get("anchor_created", False), "seconds_cli": st.get("batch", {}).get("seconds")}
        if st.get("fallback_reason"):
            out["fallback_reason"] = st["fallback_reason"]
        try:
            out["check"] = self._check_and_retake(ctx, L, lang, log, seed, out["engine"])
        except Exception as e:                       # a broken checker never throws away good takes
            log(f"voice check skipped: {e}")
            out["check"] = {"skipped": str(e)}
        (L.build_dir(lang) / "voice-engine.json").write_text(
            json.dumps({"engine": out["engine"]}), encoding="utf-8")
        return out

    def _check_and_retake(self, ctx, L, lang, log, seed, engine=None):
        """ASR each line; a take that doesn't say its line (mumbles, skips, repeats) is re-voiced with another
        seed, up to voice.retakes times; the best take of each line is kept. Needs faster-whisper, else skipped."""
        from . import qa
        vc = ctx.cfg.get("audio", {}).get("voice_check", {})
        if not vc.get("enabled", True):
            return {"checked": False}
        model = qa.asr_model(vc.get("model", "small"))
        if model is None:
            log(f"voice check: skipped ({qa.asr_missing(vc.get('model', 'small'))})")
            return {"checked": False}
        need, tries = float(vc.get("min_match", 0.85)), int(vc.get("retakes", 2))
        lines = {s["id"]: s["narration"].strip() for s in L.script(lang)["segments"]}
        vd = L.voice_dir(lang)
        best = {}
        for sid, line in lines.items():
            sc, heard = qa.line_score(model, vd / f"{sid}.wav", line, lang)
            best[sid] = {"score": sc, "heard": heard, "take": 0}
        for attempt in range(1, tries + 1):
            bad = [sid for sid, r in best.items() if r["score"] < need]
            if not bad:
                break
            log(f"voice check: retake {attempt} for {', '.join(bad)} "
                f"({', '.join(str(best[s]['score']) for s in bad)} < {need})")
            for sid in bad:                                   # keep the old take aside; the engine redoes missing wavs
                os.replace(vd / f"{sid}.wav", vd / f"{sid}.take{best[sid]['take']}.wav")
            self._take(ctx, L, lang, log, seed + 1000 * attempt, engine)
            for sid in bad:
                sc, heard = qa.line_score(model, vd / f"{sid}.wav", lines[sid], lang)
                old = vd / f"{sid}.take{best[sid]['take']}.wav"
                if sc > best[sid]["score"]:
                    best[sid] = {"score": sc, "heard": heard, "take": attempt}
                    old.unlink(missing_ok=True)
                else:                                         # new take no better: put the old one back
                    os.replace(old, vd / f"{sid}.wav")
        rep = {"checked": True, "min_match": need, "lines": best,
               "flagged": [s for s, r in best.items() if r["score"] < need]}
        (L.build_dir(lang) / "voice-check.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
        if rep["flagged"]:
            log(f"voice check: still below {need} after retakes: {', '.join(rep['flagged'])} (flagged for spot-check)")
        return {k: rep[k] for k in ("checked", "flagged")}

    def _take(self, ctx, L, lang, log, seed, engine=None):
        """Voice every line that is missing or was made from other text or by another engine (each engine keys
        its lines in voice-manifest.json). engine None: the default engine, retried after a passing GPU error;
        if it still fails, the fallback engine voices the lesson. Nothing is deleted first: the fallback
        re-voices every line it did not make itself, so one video never mixes two voices. Retakes pass the
        engine used."""
        if engine:
            return {"engine": engine, **self._take_with(engine, ctx, L, lang, log, seed)}
        name, _ = _voice_engine(ctx)
        fb = ctx.cfg["engines"]["voice"].get("fallback")
        if not fb or fb == name:                  # no fallback: the stage's own retries cover passing errors
            return {"engine": name, **self._take_with(name, ctx, L, lang, log, seed)}
        try:
            return {"engine": name, **self._take_retrying(name, ctx, L, lang, log, seed)}
        except Exception as e:                                          # noqa: BLE001
            why = str(e).splitlines()[0][:200]
            try:
                _, fd = _voice_engine(ctx, fb)
                self._cmd(fb, ctx, L, lang, fd, seed, L.build_dir(lang) / "logs" / "voice-status.json")
            except Exception as e2:                                     # noqa: BLE001
                raise RuntimeError(f"voice: {name} failed ({why}), and the fallback {fb} cannot start "
                                   f"({str(e2).splitlines()[0][:200]})") from e
            log(f"voice: {name} failed ({why}); the fallback engine {fb} voices the whole lesson")
            return {"engine": fb, "fallback_reason": why, **self._take_with(fb, ctx, L, lang, log, seed)}

    def _take_retrying(self, name, ctx, L, lang, log, seed):
        """_take_with, tried again after a pause when the error is a passing one (GPU memory, a locked file),
        qa.retries times, the same as any stage; so a brief out-of-memory doesn't hand the lesson to the
        fallback voice."""
        tries = int(ctx.cfg.get("qa", {}).get("retries", 2))
        waits = [30, 120, 300]
        for n in range(tries + 1):
            try:
                return self._take_with(name, ctx, L, lang, log, seed)
            except Exception as e:                                      # noqa: BLE001
                if n >= tries or not TRANSIENT.search(f"{type(e).__name__}: {e}"):
                    raise
                w = waits[min(n, len(waits) - 1)]
                log(f"voice: {name} retry {n + 1}/{tries} in {w}s after a passing error: {str(e).splitlines()[0][:200]}")
                time.sleep(w)

    def _cmd(self, name, ctx, L, lang, d, seed, status):
        if name == "drama3":
            return self._drama3_cmd(ctx, L, lang, d, seed, status)
        if name == "qwen3-tts":
            return self._qwen3_cmd(ctx, L, lang, d, seed, status)
        raise RuntimeError(f"no adapter for voice engine '{name}' (drama3, qwen3-tts)")

    def _take_with(self, name, ctx, L, lang, log, seed):
        status = L.build_dir(lang) / "logs" / "voice-status.json"
        status.parent.mkdir(parents=True, exist_ok=True)
        if status.exists():
            status.unlink()
        _, d = _voice_engine(ctx, name)
        cmd = self._cmd(name, ctx, L, lang, d, seed, status)
        _stream(cmd, log)
        if not status.exists():
            raise RuntimeError(f"voice engine {name} wrote no status file")
        st = json.loads(status.read_text(encoding="utf-8-sig"))
        if not st.get("ok"):
            raise RuntimeError(f"voice ({name}): {st.get('message')}")
        return st

    @staticmethod
    def _drama3_cmd(ctx, L, lang, d, seed, status):
        if not config.IS_WINDOWS:
            raise RuntimeError("Drama 3 needs the Windows PC (audio.cpp on the RTX 3070); run vc build there")
        cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
               str(config.ROOT / "pipeline" / "engines" / "drama3_voice.ps1"),
               "-ScriptFile", str(L.script_file(lang)), "-OutDir", str(L.voice_dir(lang)),
               "-Anchor", str(_anchor(ctx, lang, L)), "-StatusFile", str(status),
               "-Exe", str(config.local(d["runtime"])), "-Model", str(config.local(d["model"])),
               "-Seed", str(seed), "-CpuExpertLayers", str(d.get("cpu_expert_layers", 40))]
        ec = _expert_cache(d)
        if ec:
            cmd += ["-ExpertCacheSlots", str(ec["slots"])] + (["-PinExperts"] if ec["pin"] else [])
        smp = _sampling(d, lang)
        for k, flag in (("temperature", "-Temperature"), ("top_p", "-TopP"), ("top_k", "-TopK"), ("max_tokens", "-MaxTokens")):
            if k in smp:
                cmd += [flag, str(smp[k])]
        c = _voice_context(d)
        if c["lines"] > 0:                       # each line hears the lines before it (tone carries over)
            plan = Path(status).parent / "voice-context.json"
            plan.write_text(json.dumps(_context_plan(L.script(lang)["segments"], c["lines"], c["max_chars"]),
                                       indent=1, ensure_ascii=False), encoding="utf-8")
            cmd += ["-ContextFile", str(plan)]
        return cmd

    @staticmethod
    def _qwen3_cmd(ctx, L, lang, d, seed, status):
        py = config.local(d.get("python")) if d.get("python") else None
        if not (py and py.exists()):
            raise RuntimeError(f"Qwen3-TTS python not found at {py}: set engines.voice.qwen3-tts.python "
                               "(see pipeline/engines/qwen3_tts.py for the one-time setup)")
        anchor = _anchor(ctx, lang, L)
        cmd = [str(py), str(config.ROOT / "pipeline" / "engines" / "qwen3_tts.py"),
               "--script", str(L.script_file(lang)), "--out-dir", str(L.voice_dir(lang)),
               "--anchor", str(anchor), "--status", str(status), "--seed", str(seed),
               "--model", _model_ref(d.get("model") or "Qwen/Qwen3-TTS-12Hz-1.7B-Base"),
               "--language", (d.get("languages") or {}).get(lang, lang)]
        smp = _sampling(d, lang)
        for k in ("temperature", "top_p", "top_k"):
            if k in smp:
                cmd += ["--" + k.replace("_", "-"), str(smp[k])]
        if d.get("attn"):
            cmd += ["--attn", str(d["attn"])]
        return cmd


class Clean(Stage):
    """Voice cleanup (audio.voice_clean, GUI Settings): Resemble Enhance's denoiser alone takes the fizzy high
    hiss off each TTS take (tested 2026-12-14 on Drama 3 lines: the most hiss removed without dulling the
    voice; the full enhancer re-synthesises the voice and was not used). strength blends cleaned and original.
    Runs in its own venv (pipeline/engines/voice_clean.py); CPU by default so it never waits for the GPU.
    The raw takes are kept; pacing reads build/<lang>/voice-clean. Off: nothing runs and nothing changes."""
    name = "clean"

    def plan(self, ctx, L, lang):
        c = voice_clean_cfg(ctx.cfg)
        if not c["enabled"]:
            return {"enabled": False}, [], []
        return c, _seg_wavs(L, lang), _clean_wavs(L, lang)

    def run(self, ctx, L, lang, log):
        c = voice_clean_cfg(ctx.cfg)
        if not c["enabled"]:
            return {"enabled": False}
        cmd, status = voice_clean_command(ctx.cfg, c, _seg_wavs(L, lang), _clean_wavs(L, lang),
                                          L.build_dir(lang) / "logs" / "clean-status.json")
        status.parent.mkdir(parents=True, exist_ok=True)
        status.unlink(missing_ok=True)
        if c["device"] == "cuda":
            with gpu_lock(config.ROOT / ".zwork" / "gpu.lock", log=log):
                _stream(cmd, log)
        else:
            _stream(cmd, log)
        st = _read_json(status)
        if not st.get("ok"):
            raise RuntimeError(f"voice cleanup: {st.get('message') or 'the cleaner wrote no status file'}")
        log(f"voice cleanup: {len(st.get('files', []))} takes, strength {c['strength']}, {c['device']}, "
            f"{st.get('seconds', 0)} s")
        return {"engine": c["engine"], "strength": c["strength"], "device": c["device"], "seconds": st.get("seconds")}


def voice_clean_command(cfg: dict, c: dict, srcs: list[Path], dsts: list[Path], status: Path) -> tuple[list[str], Path]:
    """The cleaner's command line: its own venv's python (audio.voice_clean.python, set per PC)."""
    if c["engine"] != "resemble-denoise":
        raise RuntimeError(f"unknown voice cleanup engine '{c['engine']}' (resemble-denoise)")
    raw = (cfg.get("audio", {}).get("voice_clean", {}) or {}).get("python")
    py = config.local(raw) if raw else None
    if not (py and Path(py).exists()):
        raise RuntimeError(f"voice cleanup python not found at {py}: set audio.voice_clean.python in "
                           "pipeline.local.json (see pipeline/engines/voice_clean.py), or turn cleanup off in Settings")
    cmd = [str(py), str(config.ROOT / "pipeline" / "engines" / "voice_clean.py"), "--status", str(status),
           "--strength", str(c["strength"]), "--device", c["device"]]
    for a, b in zip(srcs, dsts):
        cmd += ["--pair", str(a), str(b)]
    return cmd, status


def _demo_dir(L: Lesson, lang: str) -> Path:
    return L.build_dir(lang) / "demo"


def _demo_segs(L: Lesson, lang: str) -> list[dict]:
    return [s for s in L.script(lang)["segments"] if s.get("demo")]


def _drawings(ctx: Ctx, L: Lesson, lang: str) -> dict[str, Path]:
    """{segment id: stored Code2Image drawing} for the illustration beats that have one (engines/code2image.py)."""
    sys.path.insert(0, str(config.ROOT / "pipeline"))
    from engines import code2image
    if code2image.settings(ctx.cfg)["source"] not in ("auto", "code2image") or not L.script_file(lang).exists():
        return {}
    out = {}
    for seg in L.script(lang).get("segments", []):
        b = seg.get("visual") or {}
        if isinstance(b, dict) and b.get("type") == "illustration":
            got = code2image.find(ctx.cfg, config.ROOT / "library", b.get("prompt"))
            if got:
                out[seg["id"]] = Path(got["path"])
    return out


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
                raise RuntimeError("audio demos need pedalboard: tools\\.venv\\Scripts\\python -m pip install pedalboard")
            log("installing pedalboard into the pipeline environment (one time)")
            subprocess.run([uv, "pip", "install", "--python", sys.executable, "pedalboard"], check=True)
        sys.path.insert(0, str(config.ROOT / "pipeline"))
        from sound import recipe as rcp
        if any((s["demo"].get("source") or {}).get("type") == "synth" for s in segs):
            n = rcp.prerender_synths([s["demo"] for s in segs], log=log)   # one Surge XT process for the lesson
            log(f"synth: {n} demo(s) played on Surge XT")
        info = {}
        for s in segs:
            m = rcp.render_to(s["demo"], _demo_dir(L, lang) / f"{s['id']}.wav", config.ROOT)
            info[s["id"]] = m["seconds"]
            log(f"{s['id']}: demo {m['seconds']:.2f}s")
        return {"demos": len(segs), "seconds": info}


class Music(Stage):
    """Background bed sized to the lesson, on the GPU (engines.music.default): ACE Music V1 Flash
    ("ace-music-flash", replaced ACE-Step 1.5 on 2026-12-14) or ACE-Step 1.5, falling back to the procedural
    pad (pipeline/sound/pad.py) when the model is missing or fails. mood 'none' = no music."""
    name, gpu = "music", True

    def _mood(self, ctx, L):
        return (L.spec.get("variation") or {}).get("music_mood") or ctx.cfg.get("audio", {}).get("music_mood", "curious")

    def plan(self, ctx, L, lang):
        b = L.build_dir(lang)
        m = ctx.cfg["engines"].get("music", {})
        params = {"engine": m.get("default", "pad"), "mood": self._mood(ctx, L),
                  "seed": int(hashlib.sha256(L.id.encode()).hexdigest()[:6], 16)}
        if m.get("prompt") and params["engine"] in ("ace-music-flash", "ace-step-1.5"):
            params["prompt"] = m["prompt"]                      # the owner's own words (GUI, Settings) replace the mood
        outs = [] if params["mood"] == "none" else [b / "music.wav"]
        return params, [b / "timing.json"], outs

    def run(self, ctx, L, lang, log):
        params, _, outs = self.plan(ctx, L, lang)
        if not outs:
            (L.build_dir(lang) / "music.wav").unlink(missing_ok=True)
            return {"music": "none"}
        total = json.loads((L.build_dir(lang) / "timing.json").read_text(encoding="utf-8"))["total_s"]
        sys.path.insert(0, str(config.ROOT / "pipeline"))
        if params["engine"] == "ace-music-flash":
            try:
                return self._acemusic(ctx, params, total + 1.0, outs[0], log)
            except Exception as e:                                  # noqa: BLE001
                log(f"ACE Music failed, using the procedural pad: {str(e).splitlines()[0][:200]}")
        elif params["engine"].startswith("ace-step"):
            try:
                return self._acestep(ctx, params, total + 1.0, outs[0], log)
            except Exception as e:                                  # noqa: BLE001
                log(f"ACE-Step failed, using the procedural pad: {str(e).splitlines()[0][:200]}")
        from sound import pad
        meta = pad.render_to(outs[0], total + 1.0, params["mood"] if params["mood"] in pad.MOODS else "curious",
                             params["seed"] % 1000)
        log(f"music: pad, {params['mood']}, {meta['seconds']}s")
        return {**meta, "retry": params["engine"] != "pad"}

    def _acemusic(self, ctx, params, seconds, out, log):
        a = ctx.cfg["engines"]["music"].get("ace-music-flash", {})
        cmd, env, runs = acemusic_command(a, params, seconds, out)
        shutil.rmtree(runs, ignore_errors=True)
        _stream(cmd, log, cwd=config.local(a.get("root", "{projects}/ACE-Music-V1-Flash")), env=env)
        made = sorted(runs.glob("*/music.wav"), key=lambda f: f.stat().st_mtime)
        if not made:
            raise RuntimeError(f"ACE Music wrote no music.wav under {runs}")
        subprocess.run(fit_bed_command(ctx.ffmpeg(), made[-1], out, seconds), check=True, capture_output=True)
        shutil.rmtree(runs, ignore_errors=True)
        log(f"music: ACE Music V1 Flash, {params['mood']}, {seconds:.0f}s")
        return {"engine": "ace-music-flash", "mood": params["mood"], "seconds": seconds}

    def _acestep(self, ctx, params, seconds, out, log):
        a = ctx.cfg["engines"]["music"].get("ace-step-1.5", {})
        root = config.local(a.get("root", "{projects}/ACE-Step-1.5"))
        uv = shutil.which("uv")
        if not (root and root.exists() and uv):
            raise RuntimeError(f"ACE-Step checkout not found at {root} (or uv missing)")
        caption = music_caption(a, params)
        cmd = [uv, "run", "--project", str(root), "python", str(config.ROOT / "pipeline" / "engines" / "acestep_bed.py"),
               "--root", str(root), "--caption", caption, "--duration", f"{seconds:.1f}",
               "--seed", str(params["seed"] % 100000), "--out", str(out)]
        _stream(cmd, log, cwd=root)
        log(f"music: ACE-Step, {params['mood']}, {seconds:.0f}s")
        return {"engine": "ace-step-1.5", "mood": params["mood"], "seconds": seconds}


def music_caption(a: dict, params: dict) -> str:
    """What the music model is asked for: the owner's prompt, else the mood's caption. Never vocals under a narrator."""
    if params.get("prompt"):
        p = params["prompt"].rstrip(" .,")
        return p if "no vocals" in p.lower() else p + ", instrumental, no vocals"
    return a.get("captions", {}).get(params["mood"], f"{params['mood']} instrumental background music, "
                                     "soft, unobtrusive, no vocals, for an educational video")


def music_licence(engine: str) -> dict:
    """Licence record fields for the music bed by the engine that made it."""
    if engine == "ace-music-flash":                      # checked 2026-12-14 (huggingface.co/ACE-Music/ACE-Music-V1-Flash LICENSE)
        return {"licence": "ace-music-v1-flash-community", "source_url": "https://huggingface.co/ACE-Music/ACE-Music-V1-Flash",
                "note": "commercial use allowed while yearly revenue stays under US$500k (then a separate licence); "
                        "Outputs need no credit; no training other models on Outputs"}
    if engine.startswith("ace-step"):
        return {"licence": "MIT", "source_url": "https://github.com/ace-step/ACE-Step-1.5"}
    return {"licence": "own-synthesis", "source_url": "pipeline/sound/pad.py"}


def fit_bed_command(ffmpeg: str, src: Path, dst: Path, seconds: float) -> list[str]:
    """A generated song cut (or looped, if it came out short) to the lesson's length, with a 2 s fade out."""
    fade = max(0.0, seconds - 2.0)
    return [ffmpeg, "-y", "-v", "error", "-stream_loop", "-1", "-i", str(src), "-t", f"{seconds:.2f}",
            "-af", f"afade=t=out:st={fade:.2f}:d=2", "-ar", "48000", "-ac", "2", str(dst)]


def acemusic_command(a: dict, params: dict, seconds: float, out: Path) -> tuple[list[str], dict, Path]:
    """ACE Music V1 Flash as one instrumental (no lyrics) from its own venv: python -m acemusic.generate.
    An 8 GB RTX 30 card takes the INT4 language model (no FP8 on Ampere) with ACEMUSIC_LOW_VRAM and
    ACEMUSIC_SPLIT_VOCAB (the repo's measured 8 GB setting); a.env overrides any of these per PC."""
    root = config.local(a.get("root", "{projects}/ACE-Music-V1-Flash"))
    py = config.local(a["python"]) if a.get("python") else (root / ".venv" / "Scripts" / "python.exe" if config.IS_WINDOWS
                                                            else root / ".venv" / "bin" / "python")
    models = config.local(a.get("models", "{projects}/ACE-Music-V1-Flash/models"))
    if not (py and Path(py).exists()):
        raise RuntimeError(f"ACE Music python not found at {py} (see engines.music.ace-music-flash._doc)")
    if not (models / "dit").is_dir():
        raise RuntimeError(f"ACE Music models not found in {models}")
    caption = music_caption(a, params)
    runs = out.parent / "acemusic-runs"
    cmd = [str(py), "-m", "acemusic.generate", "--models", str(models), "--caption", caption,
           "--duration", f"{min(seconds, 600.0):.1f}", "--seed", str(params["seed"] % 100000), "--out", str(runs),
           "--quiet"]
    lm = a.get("lm", "lm-int4")
    if lm:
        cmd += ["--target", str(models / lm)]
    cmd += [str(x) for x in a.get("args", [])]
    env = {**os.environ, "ACEMUSIC_LOW_VRAM": "1", "ACEMUSIC_SPLIT_VOCAB": "1", "VLLM_USE_FLASHINFER_SAMPLER": "0",
           "PYTHONUTF8": "1", **{k: str(v) for k, v in (a.get("env") or {}).items() if not k.startswith("_")}}
    return cmd, env, runs


class Sfx(Stage):
    """Sound effects: a transition at each beat change (audio.sfx.transitions) plus cues the script asks for
    (segment "sfx": "impact" | ["pop", "rise"] | {"tag": "rise", "at": "end"}).

    Every occurrence gets its OWN file (audio.sfx.variety, on by default): for each tag the stage gathers a
    small pool - library files (library/sfx, by tag) and takes from the sound-effect generator
    (engines.fx.generate: Stable Audio 3 Small-SFX; fresh seeds per lesson, kept in library/sfx/generated with a licence sidecar) - and when the video needs
    more than the pool holds it adds small variations (pipeline/sound/variety.py). With no library file and
    no generator, the own procedural one-shots (whoosh, rise, click, pop, impact) are the pool. An unknown tag
    with none of these is skipped and logged. audio.sfx.sources picks the pool: "library" (default: library first,
    generator only for a tag it has nothing fitting for), "both" or "generated" (generator first). Guide and step card:
    pipeline/sound/SFX_GUIDE.md and pipeline/sound/SFX_STEP_CARD.md."""
    name = "sfx"
    SCRIPTS = {"stable-audio-3-small-sfx": "sa3_sfx.py"}

    @staticmethod
    def _gen_cfg(ctx) -> dict:
        return (ctx.cfg.get("engines", {}).get("fx") or ctx.cfg.get("fx") or {}).get("generate") or {}

    @classmethod
    def _generators(cls, ctx) -> list[tuple[str, dict]]:
        """The enabled generators in the order to try them: the default, then the fallback(s)."""
        g = cls._gen_cfg(ctx)
        fb = g.get("fallback")
        names = [g.get("default")] + (fb if isinstance(fb, list) else [fb])
        out = []
        for n in dict.fromkeys(x for x in names if x):
            e = g.get(n)
            if isinstance(e, dict) and e.get("enabled") and (e.get("script") or n in cls.SCRIPTS):
                out.append((n, e))
        return out

    @classmethod
    def _generator(cls, ctx) -> tuple[str, dict] | None:
        gens = cls._generators(ctx)
        return gens[0] if gens else None

    @staticmethod
    def _sfx_cfg(ctx) -> dict:
        sc = {"transitions": "whoosh", "rel_db": -14, "variety": True, "sources": "library"}
        sc.update({k: v for k, v in (ctx.cfg.get("audio", {}).get("sfx") or {}).items() if not k.startswith("_")})
        return sc

    def plan(self, ctx, L, lang):
        b = L.build_dir(lang)
        cues = [[s["id"], s["sfx"]] for s in L.script(lang)["segments"] if s.get("sfx")]
        from sound import sfxlib
        idx = sfxlib.INDEX
        gens = [[n, {k: v for k, v in e.items() if not k.startswith("_")}] for n, e in self._generators(ctx)]
        return {"sfx": self._sfx_cfg(ctx), "cues": cues, "library": idx.stat().st_mtime if idx.exists() else 0,
                "generate": gens or None}, [b / "timing.json", *_sfx_timing_inputs(L, lang, cues)], [b / "sfx.json"]

    @staticmethod
    def generated_path(engine: str, tag: str, prompt: str, seconds: float, seed: int | None = None) -> Path:
        key = f"{engine}|{prompt}|{seconds}" + (f"|{seed}" if seed is not None else "")
        h = hashlib.sha256(key.encode()).hexdigest()[:8]
        safe = re.sub(r"[^a-z0-9]+", "-", tag.lower()).strip("-") or "sfx"
        return config.ROOT / "library" / "sfx" / "generated" / f"{safe}-{h}.wav"

    @staticmethod
    def _prompts(e: dict, tag: str) -> list[str]:
        p = (e.get("prompts") or {}).get(tag)
        return [str(x) for x in (p if isinstance(p, list) else [p]) if x]

    def _takes_for(self, name, e, tag, n, salt):
        """[(prompt, seconds, seed, out)] for n takes of a tag: prompts rotate, seeds are fresh per lesson
        (fresh_seeds false = the fixed seed of old, one take)."""
        prompts = self._prompts(e, tag)
        if not prompts or n <= 0:
            return []
        from sound import variety
        secs = e.get("seconds") or {}
        seconds = float(secs.get(tag, secs.get("default", 1.5)))
        fresh = e.get("fresh_seeds", True) and salt is not None
        n = max(1, min(int(n), int(e.get("takes", 4)))) if fresh else 1
        out = []
        for k in range(n):
            prompt = prompts[k % len(prompts)]
            seed = variety.take_seed(salt, tag, k) if fresh else int(e.get("seed", 7))
            out.append((prompt, seconds, seed, self.generated_path(name, tag, prompt, seconds, seed if fresh else None)))
        return out

    def _sidecar(self, name, e, tag, prompt, seed) -> dict:
        side = {"licence": e.get("licence", "unknown"), "commercial_ok": bool(e.get("commercial_ok", True)),
                "source_url": e.get("source_url", ""), "engine": name, "model": e.get("model", ""),
                "prompt": prompt, "seed": seed, "tags": [tag, "generated"]}
        for k in ("conditions", "credit_line", "credit_note"):
            if e.get(k):
                side[k] = e[k]
        if e.get("credit_line"):
            side["attribution_required"] = bool(e.get("credit_in_description", False))
        return side

    def generate_takes(self, ctx, wants: dict, log, salt: str | None = None, workdir: Path | None = None) -> dict:
        """{tag: [paths]} of generated takes for {tag: how many}. One batch per generator (the model loads once);
        a tag the default generator could not make goes to the fallback; a tag no generator makes is left out
        (the library or the built-in sound takes over). Takes are kept in library/sfx/generated with a licence
        sidecar and reused when the same lesson is built again."""
        got: dict[str, list[str]] = {}
        for name, e in self._generators(ctx):
            todo = {t: n for t, n in wants.items() if t not in got and self._prompts(e, t)}
            if not todo:
                continue
            plan = {t: self._takes_for(name, e, t, n, salt) for t, n in todo.items()}
            from sound import sfxcheck
            for t, takes in plan.items():       # a cached take that is noise or harsh (BUGS.md 2026-12-20): make it again
                for *_x, o in takes:
                    if o.exists() and (why := sfxcheck.broken_file(o) or sfxcheck.harsh_file(o, t)):
                        log(f"sfx: {o.name} is unusable ({why}); making it again")
                        o.unlink()
                        o.with_name(o.name + ".licence.json").unlink(missing_ok=True)
            jobs = [{"prompt": p, "seconds": s, "seed": sd, "out": str(o), "tag": t}
                    for t, takes in plan.items() for p, s, sd, o in takes
                    if not (o.exists() and o.with_name(o.name + ".licence.json").exists())]
            if jobs:
                py = config.local(e.get("python")) if e.get("python") else None
                if not (py and py.exists()):
                    log(f"sfx: {name} python not found at {py}; trying the next sound source")
                    continue
                wd = workdir or (config.ROOT / ".zwork" / "sfx")
                wd.mkdir(parents=True, exist_ok=True)
                jf = wd / f"jobs-{name}.json"
                jf.write_text(json.dumps(jobs, indent=1), encoding="utf-8")
                script = e.get("script") or self.SCRIPTS[name]
                cmd = [str(py), str(config.ROOT / "pipeline" / "engines" / script), "--jobs", str(jf)]
                if e.get("model"):
                    cmd += ["--model", _model_ref(e["model"])]
                if e.get("steps"):
                    cmd += ["--steps", str(int(e["steps"]))]
                if e.get("cfg_scale") is not None:
                    cmd += ["--cfg-scale", str(e["cfg_scale"])]
                if e.get("negative"):
                    cmd += ["--negative", str(e["negative"])]
                (config.ROOT / "library" / "sfx" / "generated").mkdir(parents=True, exist_ok=True)
                try:
                    with gpu_lock(config.ROOT / ".zwork" / "gpu.lock", log=log):
                        _stream(cmd, log)
                except Exception as ex:                                     # noqa: BLE001
                    log(f"sfx: {name} failed ({str(ex).splitlines()[0][:160]}); keeping the takes it made")
            made = 0
            for t, takes in plan.items():
                paths = []
                for p, _s, sd, o in takes:
                    if not o.exists():
                        continue
                    if why := sfxcheck.broken_file(o) or sfxcheck.harsh_file(o, t):
                        log(f"sfx: {o.name} from {name} is unusable ({why}); not used")
                        continue
                    side = o.with_name(o.name + ".licence.json")
                    if not side.exists():
                        side.write_text(json.dumps(self._sidecar(name, e, t, p, sd), indent=1), encoding="utf-8")
                        made += 1
                    paths.append(str(o))
                if paths:
                    got[t] = paths
            if made:
                log(f"sfx: generated {made} take(s) with {name} for {', '.join(sorted(t for t in plan if t in got))}")
        return got

    def _generate(self, ctx, tag, log, salt=None) -> str | None:
        """One generated take for a tag (the first), or None. Kept for callers that want a single sound."""
        takes = self.generate_takes(ctx, {tag: 1}, log, salt=salt).get(tag)
        if not takes and self._generators(ctx):
            log(f"sfx: no generated sound for '{tag}'; using the built-in sound")
        return takes[0] if takes else None

    def _pools(self, ctx, L, lang, counts, idx, sc, log) -> dict:
        """{tag: [(path, licence hint or None)]}: the different sounds each tag can use in this video."""
        sys.path.insert(0, str(config.ROOT / "pipeline"))
        from sound import sfx as proc, sfxlib, variety
        vary_on = bool(sc.get("variety", True))
        want = {t: (n if vary_on else 1) for t, n in counts.items()}
        gens = self._generators(ctx)
        mode = str(sc.get("sources", "library")).lower()
        self.sync_of: dict[str, float] = {}           # library file -> seconds to its loudest moment (its sidecar)
        lib: dict[str, list] = {}
        used: set[str] = set()                        # a file serves one tag per video (a pop is not also a click)
        for t, n in want.items():
            # recorded library sounds that fit the tag (length, harshness, no "wrong answer" sounds: sfxlib.fits);
            # generated takes are left to the generator step below, which makes fresh ones per lesson
            hits = sfxlib.candidates(t, L.id, max(1, min(n, 12)), idx=idx, exclude=used, recorded_only=bool(gens))
            if hits:
                lib[t] = [(str(sfxlib.resolve(h)),
                           {k: h.get(k) for k in ("licence", "commercial_ok", "source_url", "credit_line") if h.get(k)})
                          for h in hits]
                used |= {p for p, _ in lib[t]}
                self.sync_of.update({str(sfxlib.resolve(h)): float(h["sync_s"]) for h in hits if h.get("sync_s")})
                log(f"sfx: {t}: {len(hits)} library sound(s) ({', '.join(sorted({h.get('source') or 'library' for h in hits}))})")
        gen_wants = {t: n for t, n in want.items() if mode != "library" or t not in lib}
        gen = self.generate_takes(ctx, gen_wants, log, salt=L.id, workdir=L.build_dir(lang) / "sfx") if gens else {}
        pools = {}
        for t, n in want.items():
            g = [(p, None) for p in gen.get(t, [])]
            li = lib.get(t, [])
            pool = (li + g) if mode == "library" else (g + li) if mode == "generated" else \
                [x for pair in zip(g, li) for x in pair] + g[len(li):] + li[len(g):]
            if not pool and t in proc.KINDS:
                d = L.build_dir(lang) / "sfx"
                seeds = range(max(1, min(n, 4))) if t in ("whoosh", "rise") and vary_on else [0]
                for k in seeds:
                    out = d / (f"{t}.wav" if k == 0 else f"{t}-{k}.wav")
                    proc.render_to(t, out, seed=3 if k == 0 else variety.take_seed(L.id, t, k) % 10000)
                    pool.append((str(out), None))
            if pool:
                pools[t] = pool[:max(1, n)] if mode != "both" else pool
            else:
                log(f"sfx: no library sound tagged '{t}' and no built-in one; skipped (add one to library/sfx)")
        return pools

    def run(self, ctx, L, lang, log):
        params, ins, outs = self.plan(ctx, L, lang)
        sys.path.insert(0, str(config.ROOT / "pipeline"))
        from sound import sfxlib, variety
        sc = params["sfx"]
        idx = sfxlib.load()
        kind = sc.get("transitions")
        rel = float(sc.get("rel_db", -14))
        timing = {s["id"]: s for s in json.loads(ins[0].read_text(encoding="utf-8"))["segments"]}
        order = list(timing)
        occ = []                                               # what plays when, before picking the files
        if kind and kind != "none":
            for sid in order[1:]:
                occ.append({"tag": kind, "at_s": round(max(0.0, timing[sid]["start_s"] - TRANSITION_LEAD_S), 3),
                            "rel_db": rel, "why": "transition"})
        for sid, cue in params["cues"]:
            if sid not in timing:
                continue
            for c in (cue if isinstance(cue, list) else [cue]):
                c = c if isinstance(c, dict) else {"tag": str(c)}
                tag = str(c.get("tag", "")).strip().lower()
                if not tag:
                    continue
                t = timing[sid]
                at = t["start_s"] + 0.05 if c.get("at", "start") == "start" else \
                    (t["start_s"] + t.get("fit_s", 0) * 0.5 if c.get("at") == "middle" else t["start_s"] + t.get("fit_s", 0) - 0.4)
                if c.get("on_word"):                             # on the spoken word (core/wordline.py)
                    w = _word_time(ctx, L, lang, sid, c, log)
                    at = at if w is None else w - 0.03
                occ.append({"tag": tag, "at_s": round(max(0.0, at), 3), "rel_db": float(c.get("rel_db", rel + 3)),
                            "why": f"cue {sid}", "on_word": c.get("on_word")})
        trims = sc.get("tag_db") or {}                         # per-tag level trim (a chime rings on: -3 dB)
        for o in occ:
            o["rel_db"] = round(o["rel_db"] + float(trims.get(o["tag"], 0.0)), 2)
        counts: dict[str, int] = {}
        for o in occ:
            counts[o["tag"]] = counts.get(o["tag"], 0) + 1
        pools = self._pools(ctx, L, lang, counts, idx, sc, log)
        occ = [o for o in occ if o["tag"] in pools]
        cue_t = [o["at_s"] for o in occ if o["why"] != "transition"]
        occ = [o for o in occ if o["why"] != "transition" or all(abs(o["at_s"] - t) > 0.5 for t in cue_t)]
        occ.sort(key=lambda x: x["at_s"])
        occ = _beat_snap(sc, L, lang, occ, timing, log)                 # onto the music's beats (sound/beatgrid.py)
        vary_on = bool(sc.get("variety", True))
        by_tag: dict[str, list] = {}
        for o in occ:
            by_tag.setdefault(o["tag"], []).append(o)
        vdir = L.build_dir(lang) / "sfx"
        try:
            ff = ctx.ffmpeg()                                  # only needed to read non-WAV library files
        except FileNotFoundError:
            ff = None
        for tag, group in by_tag.items():
            pool = pools[tag]
            hints = dict(pool)
            if not vary_on:
                for o in group:
                    o["path"] = o["src"] = pool[0][0]
                continue
            for i, (o, (src, seed)) in enumerate(zip(group, variety.plan_occurrences([p for p, _ in pool], len(group), L.id, tag))):
                o["src"] = src
                if seed is None:
                    o["path"] = src
                    continue
                safe = re.sub(r"[^a-z0-9]+", "-", tag).strip("-") or "sfx"
                out = vdir / f"{safe}-v{i:02d}-{seed % 100000:05d}.wav"
                try:
                    variety.vary(Path(src), out, seed, ffmpeg=ff, licence=hints.get(src))
                    o["path"] = str(out)
                except Exception as ex:                                      # noqa: BLE001
                    log(f"sfx: could not vary {Path(src).name} ({str(ex)[:120]}); using it as is")
                    o["path"] = src
        for o in occ:                       # a library sound's loudest moment lands on the cut or the cue
            sync = getattr(self, "sync_of", {}).get(o.get("src") or o.get("path") or "")
            if sync is not None:
                moment = o["at_s"] + (TRANSITION_LEAD_S if o["why"] == "transition" else 0.0)
                o["at_s"] = round(max(0.0, moment - min(sync, MAX_SYNC_S)), 3)
        items = [{"path": o["path"], "at_s": o["at_s"], "rel_db": o["rel_db"], "tag": o["tag"], "why": o["why"]}
                 for o in occ if o.get("path")]
        outs[0].write_text(json.dumps(items, indent=1), encoding="utf-8")
        uniq = len({i["path"] for i in items})
        log(f"sfx: {len(items)} ({', '.join(sorted({i['tag'] for i in items})) or 'none'}), {uniq} different files")
        return {"count": len(items), "different": uniq}


TRANSITION_LEAD_S = 0.25   # a transition sound without a known sync point starts this long before the cut
MAX_SYNC_S = 1.5           # a library sound is moved at most this much earlier to put its peak on the moment


def _sfx_timing_inputs(L: Lesson, lang: str, cues: list) -> list[Path]:
    """Extra cache inputs of the sfx stage: the music bed (beat grid) and, when a cue names a word, the takes."""
    b = L.build_dir(lang)
    ins = [b / "music.wav"] if (b / "music.wav").exists() else []
    if any(isinstance(c, dict) and c.get("on_word") for _, cue in cues for c in (cue if isinstance(cue, list) else [cue])):
        ins += [w for w in _paced_wavs(L, lang) if w.exists()]
    return ins


def _word_time(ctx, L: Lesson, lang: str, sid: str, cue: dict, log) -> float | None:
    """Video time at which the cue's word starts, from words.json (made here when missing or out of date)."""
    from . import wordline
    b = L.build_dir(lang)
    script = L.script(lang)
    timing = json.loads((b / "timing.json").read_text(encoding="utf-8"))
    wavs = {s["id"]: w for s, w in zip(script["segments"], _paced_wavs(L, lang))}
    tl = wordline.ensure(b, script, timing, wavs, lang, use_asr=ctx.cfg.get("qa", {}).get("asr", True))
    hit = wordline.find(tl, sid, str(cue["on_word"]), int(cue.get("nth", 1)))
    if not hit:
        log(f"sfx: {sid} on_word '{cue['on_word']}' is not in the line; using 'at' instead")
        return None
    if tl["engine"] == "estimate":
        log(f"sfx: {sid} '{cue['on_word']}' placed by line length (install faster-whisper for word timing)")
    return float(hit["start_s"])


def _beat_snap(sc: dict, L: Lesson, lang: str, occ: list[dict], timing: dict, log) -> list[dict]:
    """audio.sfx.beat_snap: effects within window_s of a music beat move onto it; on_word cues stay on the word."""
    bs = sc.get("beat_snap") or {}
    music = L.build_dir(lang) / "music.wav"
    if not bs.get("enabled") or not music.exists():
        return occ
    from sound import beatgrid
    g = beatgrid.grid(music)
    if not g:
        log("sfx: no beat grid (install Beat This! or librosa); effects stay where they are")
        return occ
    floors = {f"cue {sid}": t["start_s"] for sid, t in timing.items()}
    occ, moved = beatgrid.snap(occ, g, float(bs.get("window_s", 0.12)), str(bs.get("transitions", "downbeat")), floors)
    log(f"sfx: {moved} of {len(occ)} moved onto the music's beats ({g['engine']}, {len(g['beats'])} beats)")
    return sorted(occ, key=lambda x: x["at_s"])


def _bed_and_sfx(ctx, L: Lesson, lang: str) -> dict:
    b = L.build_dir(lang)
    sfx = json.loads((b / "sfx.json").read_text(encoding="utf-8")) if (b / "sfx.json").exists() else []
    return {"music": b / "music.wav" if (b / "music.wav").exists() else None,
            "music_rel_db": ctx.cfg.get("audio", {}).get("music_rel_db", -20), "sfx": sfx}


class Pace(Stage):
    """Each language gets only the time its narration needs: long pauses inside a line are
    shortened, and a narrator slower than the language's target rate is sped up (pitch kept,
    capped). Faster narrators are never slowed down. Config: audio.pace."""
    name = "pace"

    def _cfg(self, ctx, lang):
        p = ctx.cfg.get("audio", {}).get("pace", {})
        return {"target_wps": p.get("target_wps", {}).get(lang), "max_speedup": p.get("max_speedup", 1.12),
                "max_pause_s": p.get("max_pause_s", 0.3), "enabled": p.get("enabled", True)}

    def plan(self, ctx, L, lang):
        params = self._cfg(ctx, lang)
        params["words"] = [len(s["narration"].split()) for s in L.script(lang)["segments"]]
        return params, _voice_takes(ctx, L, lang), _paced_wavs(L, lang)

    def run(self, ctx, L, lang, log):
        p = self._cfg(ctx, lang)
        ff = ctx.ffmpeg()
        srcs, dsts = _voice_takes(ctx, L, lang), _paced_wavs(L, lang)
        if not p["enabled"]:
            for a, b in zip(srcs, dsts):
                b.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(a, b)
            return {"tempo": 1.0}
        for a, b in zip(srcs, dsts):                              # pass 1: pauses only
            audio.tighten(ff, a, b, p["max_pause_s"], 1.0)
        words = sum(len(s["narration"].split()) for s in L.script(lang)["segments"])
        speech = sum(audio.speech_end(ff, b)[0] for b in dsts)
        wps = words / speech if speech else 0
        tempo = 1.0
        if p["target_wps"] and wps and wps < p["target_wps"]:
            tempo = min(p["target_wps"] / wps, p["max_speedup"])
        if tempo > 1.005:                                         # pass 2: tempo from the raw take
            for a, b in zip(srcs, dsts):
                audio.tighten(ff, a, b, p["max_pause_s"], tempo)
        raw = sum(audio.speech_end(ff, a)[0] for a in srcs)
        new = sum(audio.speech_end(ff, b)[0] for b in dsts)
        log(f"{words} words: {raw:.1f}s raw -> {new:.1f}s ({wps:.2f} wps after pauses, tempo x{tempo:.3f}, "
            f"target {p['target_wps']} wps)")
        return {"tempo": round(tempo, 3), "speech_raw_s": round(raw, 2), "speech_s": round(new, 2)}


class Timing(Stage):
    name = "timing"

    def plan(self, ctx, L, lang):
        segs = L.script(lang)["segments"]
        params = {"segments": [[s["id"], s.get("min_s", 0)] for s in segs],
                  "lead": audio.LEAD_IN, "gap": audio.GAP, "hold": audio.END_HOLD}
        params["demos"] = [[s["id"], s["demo"].get("mode", "after")] for s in _demo_segs(L, lang)]
        return params, _paced_wavs(L, lang) + _demo_wavs(L, lang), [L.build_dir(lang) / "timing.json"]

    def run(self, ctx, L, lang, log):
        t = audio.fit(ctx.ffmpeg(), L.script(lang)["segments"], _paced_dir(L, lang), _demo_meta(L, lang))
        out = L.build_dir(lang) / "timing.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(t, indent=2), encoding="utf-8")
        for s in t["segments"]:
            log(f"{s['id']}: speech {s['speech_s']:5.2f}s -> slot {s['fit_s']:5.2f}s")
        log(f"total {t['total_s']:.2f}s")
        return {"total_s": t["total_s"]}


def _cold_open(ctx) -> bool:
    """hooks.cold_open (default on): the first scene's entrance is not animated, so frame 0 shows its picture."""
    return bool(ctx.cfg.get("hooks", {}).get("cold_open", True))


class Visuals(Stage):
    name = "visuals"

    GENERIC = config.ROOT / "pipeline" / "visuals" / "lesson_scene.py"

    def _spec(self, L):
        """(scene file, class, orientation). A lesson without its own scene.py uses the beat DSL scene."""
        v = L.spec.get("visuals", {})
        own = L.dir / v.get("file", "scene.py")
        if own.exists():
            return own, v.get("class", "Scene"), v.get("orientation", "vertical")
        return self.GENERIC, "Lesson", v.get("orientation", "vertical")

    def plan(self, ctx, L, lang):
        f, cls, orient = self._spec(L)
        params = {"engine": "manim", "class": cls, "orientation": orient,
                  "fps": _fps(ctx, L, lang), "quality": "h",
                  "manim": ctx.cfg["engines"]["visuals"]["manim"].get("version"),
                  "variation": L.spec.get("variation", {}), "captions": _burn_captions(ctx, orient)}
        if params["captions"]:
            params["burned_captions"] = _burned_cues(ctx)
        look = brand.scene_look(brand.load())
        if look:                                      # only then, so videos made before the brand kit stay cached
            params["brand"] = look
        if _renderer(ctx, L) != "cairo":              # only then, so Cairo renders made before the toggle stay cached
            params["renderer"] = _renderer(ctx, L)
        if _cold_open(ctx):                           # frame 0 already shows the first scene's picture
            params["cold_open"] = True
        inputs = [f, L.script_file(lang), L.build_dir(lang) / "timing.json", *_demo_wavs(L, lang),
                  config.ROOT / "pipeline" / "visuals" / "live.py", config.ROOT / "pipeline" / "visuals" / "freeform.py",
                  config.ROOT / "pipeline" / "visuals" / "beats.py", config.ROOT / "pipeline" / "core" / "captions.py",
                  *VISUAL_TOOLS, *_drawings(ctx, L, lang).values()]
        return params, inputs, [L.build_dir(lang) / "render.mp4", L.build_dir(lang) / "assets.json"]

    def run(self, ctx, L, lang, log):
        from visuals import visual_report as vr
        f, cls, orient = self._spec(L)
        b = L.build_dir(lang)
        if f == self.GENERIC:                       # beat-DSL lessons: never render a script that is mostly text
            errs = vr.before_render(ctx.cfg, L.script(lang), L.spec, ctx.topic)
            if errs:
                raise vr.VisualsBlocked("visuals stopped before rendering, the script's pictures break its animation "
                                        "style: " + "; ".join(errs[:6]) + f". Rewrite the lesson (vc write "
                                        f"topics\\{ctx.topic_dir.name} --lesson {getattr(L, 'id', '<lesson>')} --lang {lang} --force) or see vc visuals-report {ctx.topic_dir.name}")
            man = prepare_assets(ctx, L, lang, log)
            (b / "assets.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
            if segclips.enabled(ctx.cfg):
                return self.run_by_segment(ctx, L, lang, log, orient, cls)
        else:
            (b / "assets.json").write_text(json.dumps({"records": []}), encoding="utf-8")
        found = self.render(ctx, L, lang, log, orient, b / "media", f"{cls}_{lang}")
        shutil.copy2(found, b / "render.mp4")
        fb, blocked = vr.after_render(ctx.cfg, b, f"{cls}_{lang}")
        for x in fb:
            log(f"fallback: {x['id']} {x.get('type') or 'no visual'} became text ({x.get('why', '')[:160]})")
        if blocked:
            raise vr.VisualsBlocked(f"{len(fb)} beat(s) could not be drawn and became text: {vr.explain(fb)}. "
                                    f"Fix them or raise engines.visuals.max_fallbacks; details in vc visuals-report "
                                    f"{ctx.topic_dir.name}")
        return {"render": str(found), "fallbacks": len(fb)}

    def run_by_segment(self, ctx, L, lang, log, orient: str, cls: str) -> dict:
        """One clip per segment (core/segclips.py): render the ones whose key changed, reuse the rest, join."""
        from visuals import visual_report as vr
        b = L.build_dir(lang)
        params, ins, _ = self.plan(ctx, L, lang)
        todo, fb, ids = self.by_segment(ctx, L, lang, log, orient, f"{cls}_{lang}", b / "clips", b / "render.mp4",
                                        params, [x for x in ins if x.suffix == ".py"])
        (b / "logs").mkdir(exist_ok=True)
        (b / "logs" / f"fallbacks-{cls}_{lang}.json").write_text(json.dumps(fb, indent=1, ensure_ascii=False),
                                                                encoding="utf-8")
        for x in fb:
            log(f"fallback: {x['id']} {x.get('type') or 'no visual'} became text ({x.get('why', '')[:160]})")
        if len(fb) > int(ctx.cfg["engines"]["visuals"].get("max_fallbacks", 0)):
            raise vr.VisualsBlocked(f"{len(fb)} beat(s) could not be drawn and became text: {vr.explain(fb)}. "
                                    f"Fix them or raise engines.visuals.max_fallbacks; details in vc visuals-report "
                                    f"{ctx.topic_dir.name}")
        return {"render": str(b / "render.mp4"), "fallbacks": len(fb), "rendered": todo, "reused": len(ids) - len(todo)}

    def by_segment(self, ctx, L, lang, log, orient: str, base: str, clips: Path, out: Path, params: dict,
                   code: list[Path]) -> tuple[list[str], list[dict], list[str]]:
        """Render the scenes of one orientation whose key changed into `clips`/<sid>.mp4, reuse the rest, and join
        them into `out`. Used for the vertical render (clips/) and the 16:9 copy (clips-h/). Returns
        (rendered ids, what fell back to text across all clips, all ids)."""
        from visuals import visual_report as vr
        b = L.build_dir(lang)
        clips.mkdir(parents=True, exist_ok=True)
        sc = L.script(lang)
        ids = [x["id"] for x in sc.get("segments", [])]
        wf = scene_words(ctx, L, lang, log) if _burn_captions(ctx, orient) else None
        words = _read_json(wf).get("words") if wf else None
        demo = {w.stem: [w] for w in _demo_wavs(L, lang)}
        for sid, png in _drawings(ctx, L, lang).items():            # a new drawing redoes only its own scene
            demo.setdefault(sid, []).append(png)
        want = segclips.keys(sc, _read_json(b / "timing.json") or None, words, params, code, demo)
        secs = {s["id"]: float(s["fit_s"]) for s in _read_json(b / "timing.json").get("segments", [])}
        todo = segclips.stale(clips, want)
        gone = segclips.prune(clips, ids)
        for old in [base, *(f"{base}_{x}" for x in ids)]:            # per-clip records below replace them
            (b / "logs" / f"fallbacks-{old}.json").unlink(missing_ok=True)
        log(f"{'16:9 copy' if orient == 'horizontal' else 'visuals'} by segment: {len(todo)} of {len(ids)} to render"
            + (f" ({', '.join(todo)})" if todo and len(todo) < len(ids) else "")
            + (f"; removed old clips {', '.join(gone)}" if gone else ""))
        overlaid = False
        media = b / f"media-seg{'-h' if orient == 'horizontal' else ''}"
        for sid in todo:
            name = f"{base}_{sid}"
            found = self.render(ctx, L, lang, log, orient, media, name, only=sid)
            segclips.check_length(sid, audio.probe_seconds(ctx.ffmpeg(), found), secs.get(sid))
            overlaid |= found.stem.endswith("-overlaid")
            (clips / f"{sid}.mp4").unlink(missing_ok=True)       # never write through a hard link edit/media holds
            shutil.copy2(found, clips / f"{sid}.mp4")
            segclips.record(clips, sid, want[sid], vr.fallbacks(b, name))
            (b / "logs" / f"fallbacks-{name}.json").unlink(missing_ok=True)
            shutil.rmtree(media, ignore_errors=True)                  # the clip is kept; Manim's files are not
        overlaid |= any(_read_json(b / "assets.json").get("overlays") or {})
        segclips.join(ctx.ffmpeg(), clips, ids, out,
                      encode.video_args(ctx.cfg, ctx.ffmpeg(), log) if overlaid else None, log)
        return todo, segclips.fallbacks(clips, ids), ids

    def render(self, ctx, L, lang, log, orientation: str, media: Path, name: str, only: str | None = None,
               quality: str = "h", assets: Path | None = None) -> Path:
        """Render the lesson scene in one orientation; returns the mp4 Manim wrote.
        only: one segment id (scene board preview), quality: Manim's l/m/h, assets: the manifest to use."""
        f, cls, _ = self._spec(L)
        b = L.build_dir(lang)
        assets = assets or b / "assets.json"
        # equations: one shared LaTeX->SVG cache, so a formula rendered once never needs LaTeX again
        tex_dir = config.ROOT / "library" / "tex-cache"
        tex_dir.mkdir(parents=True, exist_ok=True)
        cfg_file = b / "manim.cfg"
        b.mkdir(parents=True, exist_ok=True)
        cfg_file.write_text(f"[CLI]\ntex_dir = {tex_dir.as_posix()}\n", encoding="utf-8")
        no_latex = [t for t in ("latex", "dvisvgm") if not config.find_tool(t)]
        if no_latex:
            log(f"note: {', '.join(no_latex)} not found; equations must already be in library/tex-cache")
        env = dict(os.environ, VC_LANG=lang, VC_SCRIPT=str(L.script_file(lang)),
                   VC_TIMING=str(b / "timing.json") if (b / "timing.json").exists() else "", PYTHONIOENCODING="utf-8",
                   VC_ORIENTATION=orientation, VC_VARIATION=json.dumps(L.spec.get("variation", {})),
                   VC_DEMO_DIR=str(_demo_dir(L, lang)), VC_CAPTIONS="1" if _burn_captions(ctx, orientation) else "0",
                   VC_ASSETS=str(assets) if assets.exists() else "", VC_ONLY=only or "",
                   VC_OVERLAYS=str(b / f"overlays-{name}.json"),
                   VC_CAPTION_CHARS=str(_burned_cues(ctx)["max_chars"]), VC_CAPTION_LINES=str(_burned_cues(ctx)["max_lines"]),
                   VC_CAPTION_STYLE=_burned_cues(ctx)["style"], VC_COLD_OPEN="1" if _cold_open(ctx) else "0",
                   VC_FALLBACKS=str(b / "logs" / f"fallbacks-{name}.json"))
        words = scene_words(ctx, L, lang, log) if _burn_captions(ctx, orientation) else None
        env["VC_WORDS"] = str(words) if words else ""
        look = brand.scene_look(brand.load())
        env["VC_BRAND"] = json.dumps(look) if look else ""
        cmd = [config.render_python(ctx.cfg), "-m", "manim", f"-q{quality}", "--fps", str(_fps(ctx, L, lang)),
               str(f), cls, "-o", name, "--media_dir", str(media), "--disable_caching",
               "--config_file", str(cfg_file)]
        if _renderer(ctx, L) == "opengl":
            cmd.append("--renderer=opengl")
        try:
            _stream(cmd, log, cwd=L.dir, env=env)
        except RuntimeError as e:
            if no_latex and "FileNotFoundError" in str(e):
                raise RuntimeError("a new equation needs LaTeX, which is not installed on this PC "
                                   "(install MiKTeX: winget install MiKTeX.MiKTeX)") from e
            raise
        found = sorted(media.rglob(f"{name}.mp4"), key=lambda p: p.stat().st_mtime)
        if not found:
            raise RuntimeError(f"manim wrote no {name}.mp4 under {media}")
        clips = _read_json(assets).get("overlays") or {}
        if clips:
            from visuals import overlays
            return overlays.composite(ctx.ffmpeg(), found[-1], b / f"overlays-{name}.json", clips,
                                      found[-1].with_name(f"{name}-overlaid.mp4"),
                                      encode.video_args(ctx.cfg, ctx.ffmpeg(), log), log)
        return found[-1]


VISUAL_TOOLS = [config.ROOT / "pipeline" / "visuals" / n for n in ("assets.py", "overlays.py", "raster_icons.py")] + \
    [config.ROOT / "pipeline" / "engines" / n for n in ("blender_shot.py", "blender_turntable.py", "effectcraft_title.py",
                                                                   "blender_spec.py", "blender_scene.py", "air.py", "notation.py",
                                                                   "comfy_images.py", "assembly_spec.py",
                                                                   "blender_assembly.py")]
ACCENT_HEX = {"amber": "#FF9F1C", "mint": "#4FD1A5", "coral": "#FF6B6B"}      # same as visuals/lesson_scene.py
STAGE_BG = "#0F1726"                                                          # lesson_scene.BG: icons are flattened on it
SCENE_PX = (960, 960)                                                         # Blender scene beats: square clips
ASSEMBLY_PX = (864, 1152)                                                     # 3D assembly beats: a tall 3:4 clip
WIDE_PX = (1920, 1080)                                                        # both, in a lesson made for 16:9


TALL_PX = (1080, 1920)                                                        # a vertical scene with a climbing wave


def clip_px(L: Lesson, kind: str, beat: dict | None = None) -> tuple[int, int]:
    """Size of a Blender clip: the shape of the video it goes in, so the picture fills it."""
    if (L.spec.get("visuals") or {}).get("orientation") == "horizontal":
        return WIDE_PX
    from engines.blender_spec import climbs
    if any(climbs(it) for it in (beat or {}).get("items") or []):
        return TALL_PX
    return ASSEMBLY_PX if kind == "assembly" else SCENE_PX


def assembly_style(ctx: Ctx) -> str | None:
    """The topic guide's "3D style:" line (toon or flat); None lets the beat's own style or toon stand."""
    from brain import topic_guides, writer
    try:
        return topic_guides.assembly_style(topic_guides.load(writer.guide_id(ctx.topic)))
    except Exception:                                               # noqa: BLE001 - a guide problem keeps the default
        return None


def word_starts(L: Lesson, lang: str) -> dict:
    """Word start times per take from build/<lang>/words.json (made for word-by-word captions), if any."""
    w = _read_json(L.build_dir(lang) / "words.json").get("words") or {}
    return {sid: [float(a) for a, _ in v] for sid, v in w.items()}


def prepare_assets(ctx: Ctx, L: Lesson, lang: str, log, only: str | None = None) -> dict:
    """Pictures for icon, icons, image, illustration, object and title beats and the anchor, before Manim runs:
    icons and photos (visuals/assets.py), icons as PNGs (visuals/raster_icons.py, Cairo), Blender turntables
    and EffectCraft titles as transparent frame sequences. The scene reads the manifest (VC_ASSETS); whatever is
    missing falls back to text. Never fails the stage: a picture problem is logged and skipped."""
    sys.path.insert(0, str(config.ROOT / "pipeline"))
    from visuals import assets
    lib = config.ROOT / "library"
    sc = L.script(lang)
    if only:                                                        # a scene board preview: that segment's pictures
        sc = {**sc, "segments": [x for x in sc.get("segments", []) if x.get("id") == only]}
    try:
        man = assets.prepare(sc, lib, log=log)
    except Exception as e:                                          # noqa: BLE001
        log(f"assets: skipped ({e})")
        man = {"icons": {}, "images": {}, "records": [], "missing": []}
    accent = ACCENT_HEX.get(L.spec.get("variation", {}).get("accent", "amber"), ACCENT_HEX["amber"])
    jobs = []
    for info in man["icons"].values():
        colour = None if info.get("colour") else accent
        png = Path(info["svg"]).with_suffix(f".{(colour or 'own').lstrip('#').lower()}-on-{STAGE_BG.lstrip('#').lower()}.png")
        info["png"] = str(png)
        if not png.exists():
            jobs.append({"svg": info["svg"], "png": str(png), "colour": colour, "bg": STAGE_BG})
    if jobs:
        jf = L.build_dir(lang) / "icon-jobs.json"
        jf.write_text(json.dumps(jobs), encoding="utf-8")
        try:
            r = subprocess.run([config.render_python(ctx.cfg), str(config.ROOT / "pipeline" / "visuals" / "raster_icons.py"),
                                str(jf)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
            log((r.stdout or r.stderr).strip().splitlines()[-1] if (r.stdout or r.stderr).strip() else "icons: no output")
        except (subprocess.SubprocessError, OSError) as e:
            log(f"icons: rasterising failed ({e})")
    man["illustrations"] = {}
    from engines import code2image, comfy_images
    src = code2image.settings(ctx.cfg)["source"]               # auto: a Code2Image drawing first, then ComfyUI
    waiting = 0
    for prompt in comfy_images.wanted(sc):
        got = code2image.find(ctx.cfg, lib, prompt) if src in ("auto", "code2image") else None
        if got or src in ("code2image", "off"):
            if got:
                man["illustrations"][prompt] = {"path": got["path"], "credit": ""}
                man["records"].append(got["record"])
            else:
                waiting += src == "code2image"
            continue
        try:
            got = comfy_images.generate(ctx.cfg, prompt, lib, lambda: gpu_lock(config.ROOT / ".zwork" / "gpu.lock", log=log),
                                        log)
        except Exception as e:                                      # noqa: BLE001 - the beat shows its label instead
            log(f"images: {prompt[:40]!r} skipped ({e})")
            got = None
        if got:
            man["illustrations"][prompt] = {"path": got["path"], "credit": ""}
            man["records"].append(got["record"])
    if waiting:
        log(f"images: {waiting} illustration(s) wait for a Code2Image drawing (vc code2image todo {L.dir.parents[1].name}); "
            "until then they show their icon or label")
    man["overlays"] = {}
    tpath = L.build_dir(lang) / "timing.json"
    fit_s = {s["id"]: float(s["fit_s"]) for s in _read_json(tpath).get("segments", [])} if tpath.exists() else {}
    from engines import assembly_spec, blender_shot, blender_spec, effectcraft_title, notation
    timing = _read_json(tpath) if tpath.exists() else {}
    starts = word_starts(L, lang)
    for seg in sc.get("segments", []):
        b, sid = seg.get("visual") or {}, seg.get("id")
        clip = None
        try:
            if b.get("type") == "title" and b.get("text"):
                clip = effectcraft_title.render(ctx.cfg, b["text"], fit_s.get(sid, 4.0), lib,
                                                b.get("preset") or "bounceInWords", log)
            elif b.get("type") == "object":
                icon = man["icons"].get(str(b.get("icon") or ""), {}).get("svg")
                clip = blender_shot.render(ctx.cfg, b, lib, icon, assets.http_get,
                                           lambda: gpu_lock(config.ROOT / ".zwork" / "gpu.lock", log=log), log)
            elif b.get("type") == "scene":
                # each segment is rendered on its own, so its clip opens at its first frame
                clip = blender_spec.render(ctx.cfg, b, max(1.0, fit_s.get(sid, 4.0)), *clip_px(L, "scene", b), lib,
                                           assets.http_get,
                                           lambda: gpu_lock(config.ROOT / ".zwork" / "gpu.lock", log=log), log)
            elif b.get("type") == "assembly":
                # moves land on their words: the take starts after the lead-in
                clip = assembly_spec.render(ctx.cfg, b, max(1.0, fit_s.get(sid, 4.0)), *clip_px(L, "assembly"), lib,
                                            narration=seg.get("narration", ""), starts=starts.get(sid),
                                            offset=-float(timing.get("lead_in_s", 0.15)),
                                            style=assembly_style(ctx), get=assets.http_get,
                                            lock=lambda: gpu_lock(config.ROOT / ".zwork" / "gpu.lock", log=log), log=log)
            elif b.get("type") == "score":
                clip = notation.render(ctx.cfg, b, lib, log)
        except Exception as e:                                      # noqa: BLE001 - the beat falls back to Manim
            log(f"{sid}: {b.get('type')} clip skipped ({e})")
        if clip:
            man["records"] += clip.pop("records", None) or [clip.pop("record")]
            clip.pop("record", None)
            man["overlays"][sid] = {**clip, "kind": b["type"]}
            log(f"{sid}: {b['type']} clip ready")
    return man


def _renderer(ctx: Ctx, L=None) -> str:
    """Manim renderer, engines.visuals.manim.renderer: "cairo" (CPU, default) or "opengl" (GPU). GUI: Settings.
    A lesson's own scene can pin one with visuals.renderer in its plan (e.g. a scene that plays rendered frames
    through ImageMobject, which only works on Cairo); the lesson's choice wins over the PC's."""
    own = ((L.spec.get("visuals") or {}).get("renderer") if L is not None else None)
    r = own or ctx.cfg.get("engines", {}).get("visuals", {}).get("manim", {}).get("renderer", "cairo")
    return r if r in ("cairo", "opengl") else "cairo"


def _lufs(ctx: Ctx) -> float:
    """Loudness target for this topic's platforms: audio.loudness_lufs by profile name, then "default", then -14.
    With several platforms the quietest target wins, so no platform turns the video down."""
    table = ctx.cfg.get("audio", {}).get("loudness_lufs", {})
    names = list(config.profiles(ctx.cfg, ctx.topic.get("profiles")))
    vals = [float(table[n]) for n in names if n in table]
    return min(vals) if vals else float(table.get("default", table.get("shorts", -14)))


def _wants_horizontal(ctx: Ctx) -> bool:
    """A horizontal copy is made when a selected platform is horizontal, formats.orientation lists it,
    or the topic asks for a long-form compilation."""
    profs = config.profiles(ctx.cfg, ctx.topic.get("profiles"))
    return ("horizontal" in ctx.cfg.get("formats", {}).get("orientation", [])
            or any(p.get("orientation") == "horizontal" for p in profs.values())
            or bool(ctx.topic.get("long_form")))


def _burned_cues(ctx: Ctx) -> dict:
    """Size of the captions drawn into the picture: a few words at a time (captions.burned in the config)."""
    b = ctx.cfg.get("captions", {}).get("burned", {})
    style = b.get("style", "phrase")
    return {"max_chars": int(b.get("max_chars", 26)), "max_lines": int(b.get("max_lines", 1)),
            "style": style if style in CAPTION_STYLES else "phrase"}


CAPTION_STYLES = ("phrase", "words")        # captions.burned.style: whole cue, or the word being said lit up


def scene_words(ctx: Ctx, L: Lesson, lang: str, log=print) -> Path | None:
    """Word start/end times of each take for word-by-word burned captions (build/<lang>/words.json), from the
    narrator's own takes (faster-whisper, captions.word_timing "asr"). Reused while the takes are unchanged;
    None when the style is "phrase" or no word timing is available (the scene then times words by length)."""
    if _burned_cues(ctx)["style"] != "words":
        return None
    out = L.build_dir(lang) / "words.json"
    wavs = {s["id"]: w for s, w in zip(L.script(lang)["segments"], _paced_wavs(L, lang)) if w.exists()}
    stamp = {sid: [w.stat().st_size, w.stat().st_mtime_ns] for sid, w in wavs.items()}
    old = _read_json(out)
    if old.get("stamp") == stamp and old.get("words"):
        return out
    if ctx.cfg.get("captions", {}).get("word_timing", "asr") != "asr":
        return None
    from . import captions
    words = {sid: captions.words_for(w, lang) for sid, w in wavs.items()}
    words = {sid: [[round(a, 3), round(b, 3)] for a, b in v] for sid, v in words.items() if v}
    if not words:
        log("captions: word-by-word timed by text length (install faster-whisper for the narrator's own timing)")
        return None
    out.write_text(json.dumps({"stamp": stamp, "words": words}), encoding="utf-8")
    return out


def _burn_captions(ctx: Ctx, orientation: str) -> bool:
    """Captions are drawn into the picture when a selected platform of this orientation asks for it
    (burn_captions). With no such platform, vertical copies keep them (short-form habit) and horizontal copies
    leave them out: long-form viewers get the .srt as soft captions instead."""
    profs = [p for p in config.profiles(ctx.cfg, ctx.topic.get("profiles")).values()
             if p.get("orientation", "vertical") == orientation]
    default = orientation == "vertical"
    return any(p.get("burn_captions", default) for p in profs) if profs else default


class Assemble(Stage):
    name = "assemble"

    def plan(self, ctx, L, lang):
        a = ctx.cfg.get("audio", {})
        params = {"lufs": _lufs(ctx), "true_peak": a.get("true_peak_dbfs", -1.5), "music": None}
        b = L.build_dir(lang)
        params["music_rel_db"] = ctx.cfg.get("audio", {}).get("music_rel_db", -20)
        params["video_encoder"] = encode.wanted(ctx.cfg)
        return params, [b / "render.mp4", b / "timing.json", *_paced_wavs(L, lang), *_demo_wavs(L, lang),
                        b / "music.wav", b / "sfx.json"], [b / "master.mp4", b / "timeline.json"]

    def run(self, ctx, L, lang, log):
        params, _, outs = self.plan(ctx, L, lang)
        b = L.build_dir(lang)
        timing = json.loads((b / "timing.json").read_text(encoding="utf-8"))
        bs = _bed_and_sfx(ctx, L, lang)
        res = audio.mix(ctx.ffmpeg(), b / "render.mp4", _paced_dir(L, lang), timing, outs[0],
                        lufs=params["lufs"], true_peak=params["true_peak"], log=log,
                        demo_dir=_demo_dir(L, lang), stems_dir=b / "stems", cfg=ctx.cfg, **bs)
        from . import timeline
        tl = timeline.build(ctx.ffmpeg(), b, timing, _paced_dir(L, lang), _demo_dir(L, lang), bs["sfx"], bs["music"],
                            res, timeline.video_info(ctx.ffmpeg(), b / "render.mp4"), params["true_peak"],
                            script=L.script(lang), name=f"{L.id}-{lang}")
        outs[1].write_text(json.dumps(tl, indent=1, ensure_ascii=False), encoding="utf-8")
        return res


class Landscape(Stage):
    """Horizontal (16:9) copy of a vertical lesson for YouTube long-form and compilations: the beat scene is
    rendered again in landscape (it lays out relative to the frame) and gets the finished mix from master.mp4,
    so the sound is identical and nothing is mixed twice. Lessons with their own scene.py are left vertical."""
    name = "landscape"
    gpu = True

    def plan(self, ctx, L, lang):
        b = L.build_dir(lang)
        vis = STAGE_OBJS["visuals"]
        f, cls, orient = vis._spec(L)
        on = _wants_horizontal(ctx) and orient == "vertical" and f == vis.GENERIC
        if not on:
            return {"enabled": False}, [], [b / "landscape.json"]
        params = {"enabled": True, "fps": _fps(ctx, L, lang), "variation": L.spec.get("variation", {}),
                  "captions": _burn_captions(ctx, "horizontal"),
                  "manim": ctx.cfg["engines"]["visuals"]["manim"].get("version")}
        look = brand.scene_look(brand.load())
        if look:
            params["brand"] = look
        if _renderer(ctx, L) != "cairo":
            params["renderer"] = _renderer(ctx, L)
        if segclips.enabled(ctx.cfg):                     # only then, so 16:9 copies rendered whole stay cached
            params["per_segment"] = True
        return params, [f, L.script_file(lang), b / "timing.json", b / "master.mp4", *_demo_wavs(L, lang)], \
            [b / "landscape.json", b / "master-h.mp4"]

    def run(self, ctx, L, lang, log):
        params, ins, outs = self.plan(ctx, L, lang)
        b = L.build_dir(lang)
        if not params["enabled"]:
            outs[0].write_text(json.dumps({"enabled": False}), encoding="utf-8")
            return {"enabled": False}
        vis = STAGE_OBJS["visuals"]
        cls = vis._spec(L)[1]
        info = {"enabled": True}
        if params.get("per_segment"):                    # scene by scene, like the vertical render: a redo
            vp, vins, _ = vis.plan(ctx, L, lang)                                   # re-renders only its scenes
            todo, fb, ids = vis.by_segment(ctx, L, lang, log, "horizontal", f"{cls}_{lang}_h", b / "clips-h",
                                           b / "render-h.mp4", {**vp, "landscape": params},
                                           [x for x in vins if x.suffix == ".py"])
            render = b / "render-h.mp4"
            info.update(rendered=todo, reused=len(ids) - len(todo), fallbacks=len(fb))
        else:
            render = vis.render(ctx, L, lang, log, "horizontal", b / "media-h", f"{cls}_{lang}_h")
        mux_audio(ctx.ffmpeg(), render, b / "master.mp4", outs[1])
        info.update(file=str(outs[1]), seconds=round(audio.probe_seconds(ctx.ffmpeg(), outs[1]), 2))
        outs[0].write_text(json.dumps(info, indent=2), encoding="utf-8")
        return info


def mux_audio(ffmpeg: str, video: Path, audio_from: Path, out: Path) -> None:
    """Picture from one file, sound from another, no re-encode; stops at the shorter of the two."""
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(video), "-i", str(audio_from), "-map", "0:v:0", "-map", "1:a:0",
                    "-c", "copy", "-shortest", "-movflags", "+faststart", str(out)], check=True)


class Edit(Stage):
    """Editable project (M5): timeline.json -> edit/lesson.otio (OpenTimelineIO, opens in Kdenlive 25.04+) and
    FilmCraft .fcproj (engines/filmcraft.py, ids from config/filmcraft-commands.json). Never blocks delivery:
    whatever can't be made is recorded in edit/status.json and the FFmpeg master ships as before."""
    name = "edit"

    def plan(self, ctx, L, lang):
        ed = ctx.cfg.get("engines", {}).get("editor", {})
        b = L.build_dir(lang)
        mp = config.ROOT / "config" / "filmcraft-commands.json"
        ot = ed.get("otio", {"enabled": True, "mode": "stems"})
        params = {"editor": ed.get("default", "filmcraft"), "export": bool(ed.get("filmcraft", {}).get("export_with_filmcraft")),
                  "map": hashlib.sha256(mp.read_bytes()).hexdigest()[:12] if mp.exists() else None,
                  "otio": ot.get("mode", "stems") if ot.get("enabled", True) else None}
        return params, [b / "timeline.json"], [b / "edit" / "status.json"]

    def run(self, ctx, L, lang, log):
        params, _, outs = self.plan(ctx, L, lang)
        b = L.build_dir(lang)
        otio = None
        if params["otio"]:
            from . import otio_export
            try:
                tl = json.loads((b / "timeline.json").read_text(encoding="utf-8"))
                otio = str(otio_export.write(tl, b, b / "edit" / "lesson.otio", params["otio"]))
                log(f"edit: OpenTimelineIO ({params['otio']}) for Kdenlive: {otio}")
            except Exception as e:                                       # noqa: BLE001 - never block delivery
                log(f"edit: OpenTimelineIO export failed: {e}")
        if params["editor"] != "filmcraft":
            res = {"ok": False, "status": f"editor {params['editor']}: timeline.json only"}
        else:
            sys.path.insert(0, str(config.ROOT / "pipeline"))
            from engines import filmcraft
            try:
                res = filmcraft.build(ctx.cfg, b, log, export=params["export"])
            except Exception as e:                                       # noqa: BLE001 - never block delivery
                res = {"ok": False, "status": f"error: {e}"}
        if not res.get("ok"):
            log(f"edit: {res['status']} (the FFmpeg master is delivered as usual)")
        res["otio"] = otio
        outs[0].parent.mkdir(parents=True, exist_ok=True)
        outs[0].write_text(json.dumps(res, indent=2), encoding="utf-8")
        return res


class Deliver(Stage):
    name = "deliver"

    def plan(self, ctx, L, lang):
        profs = config.profiles(ctx.cfg, ctx.topic.get("profiles"))
        params = {"profiles": profs}
        finish = brand.finish_params(brand.load())
        if finish:                                    # watermark / intro / outro (with each file's hash)
            params["brand"] = finish
        b = L.build_dir(lang)
        return params, [b / "master.mp4", b / "landscape.json"], [ctx.out_dir / f"{L.id}-{lang}.mp4", b / "deliver.json"]

    def run(self, ctx, L, lang, log):
        params, ins, outs = self.plan(ctx, L, lang)
        secs = audio.probe_seconds(ctx.ffmpeg(), ins[0])
        checks = {}
        for name, p in params["profiles"].items():
            problems = []
            if secs < p.get("min_s", 0):
                problems.append(f"{secs:.0f}s is under the {p['min_s']}s minimum")
            if secs > p.get("max_s", 1e9):
                problems.append(f"{secs:.0f}s is over the {p['max_s']}s maximum")
            checks[name] = {"ok": not problems, "problems": problems}
            log(f"{name}: {'ok' if not problems else '; '.join(problems)}")
        outs[0].parent.mkdir(parents=True, exist_ok=True)
        kit = brand.load() if params.get("brand") else None
        vargs = encode.video_args(ctx.cfg, ctx.ffmpeg(), log)

        def finish(src: Path, dst: Path) -> Path:
            """The master with the brand kit's watermark, intro and outro, else a plain copy."""
            if not (kit and brand.apply(ctx.ffmpeg(), src, dst, kit, vargs, log)):
                shutil.copy2(src, dst)
            return dst
        finish(ins[0], outs[0])
        info = {"seconds": round(secs, 2), "profiles": checks, "file": str(outs[0]), "brand": params.get("brand")}
        hz = L.build_dir(lang) / "master-h.mp4"
        if _read_json(ins[1]).get("enabled") and hz.exists():
            info["file_horizontal"] = str(finish(hz, ctx.out_dir / f"{L.id}-{lang}-h.mp4"))
        outs[1].write_text(json.dumps(info, indent=2), encoding="utf-8")
        try:                       # every final video lands in output/<topic>/ at once (core/outbox.py)
            from . import outbox
            r = outbox.export(ctx.cfg, ctx.topic_dir, L.id, lang, source="build", log=log)
            if r:
                info["output"] = str(Path(r["folder"]) / r["files"]["video"])
        except Exception as e:     # noqa: BLE001 - the copy never fails a delivered video
            log(f"output: could not copy {L.id}-{lang} to the output folder: {e}")
        return info


class Qa(Stage):
    """Automatic QA on the master (pipeline/core/qa.py). Never blocks delivery; flags the spot-check."""
    name = "qa"

    def plan(self, ctx, L, lang):
        a = ctx.cfg.get("audio", {})
        q = ctx.cfg.get("qa", {})
        b = L.build_dir(lang)
        params = {"lufs": _lufs(ctx), "tp": a.get("true_peak_dbfs", -1.5),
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
        _qa_extras(ctx, L, lang, res, log)                 # fact list, word cues, review sheets (never blocks)
        outs[0].write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
        for e in res["errors"]:
            log(f"QA: {e}")
        for w in res["warnings"]:
            log(f"QA note: {w}")
        if not res["asr_checked"] and params["asr"]:
            log(f"QA: narration not checked against the script ({qa.asr_missing()})")
        return {"ok": res["ok"], "errors": len(res["errors"])}


def _qa_extras(ctx, L: Lesson, lang: str, res: dict, log) -> None:
    """Adds to the QA result: the fact list gate (brain/factlist.py), the word cue check (core/wordline.py) and
    the review round's sheets and automatic checks (review/). Each part failing to run is a note, never a crash."""
    rv = ctx.cfg.get("review", {})
    b = L.build_dir(lang)
    script = L.script(lang)
    mode = rv.get("facts_gate", "warn")
    if mode != "off":
        try:
            from brain import factlist
            fg = factlist.gate(L.dir, lang)
            res["facts"] = fg
            if not fg["has_factlist"]:
                res["warnings"].append("no factlist.json: numbers and names on screen are not tied to sources")
            (res["errors"] if mode == "block" else res["warnings"]).extend(f"facts: {e}" for e in fg["errors"])
        except Exception as ex:                                             # noqa: BLE001
            res["warnings"].append(f"fact list check did not run ({str(ex)[:160]})")
    from . import wordline
    if wordline.cues(script) and (b / "timing.json").exists():
        try:
            timing = json.loads((b / "timing.json").read_text(encoding="utf-8"))
            wavs = {s["id"]: w for s, w in zip(script["segments"], _paced_wavs(L, lang))}
            tl = wordline.ensure(b, script, timing, wavs, lang, use_asr=ctx.cfg.get("qa", {}).get("asr", True))
            errs, placed = wordline.check_built(script, tl)
            res["cues"] = {"engine": tl["engine"], "placed": placed, "errors": errs}
            res["errors"].extend(f"cue: {e}" for e in errs)
        except Exception as ex:                                             # noqa: BLE001
            res["warnings"].append(f"word cue check did not run ({str(ex)[:160]})")
    if rv.get("prepare_after_qa", True):
        try:
            from review import loop
            hk = ctx.cfg.get("hooks", {})
            r = loop.prepare(ctx.ffmpeg(), b / "master.mp4", b / "review", b / "logs" / "visuals.log",
                             {"first_frame_min_content": hk.get("first_frame_min_content", 0.05), **rv})
            res["review"] = r
            auto = json.loads((Path(r["round_dir"]) / "auto.json").read_text(encoding="utf-8"))
            res["warnings"].extend(f"review: {i['check']} at {i['at_s']} s: {i['what']}" for i in auto["issues"]
                                   if i["check"] in ("flicker", "hook", "still", "first_frame"))
            log(f"review: sheets and TASK.md in {r['round_dir']} ({r['issues']} automatic issue(s)); "
                f"score with: vc review score {b / 'review'} scores.json")
        except Exception as ex:                                             # noqa: BLE001
            res["warnings"].append(f"review sheets not made ({str(ex)[:160]})")
    res["ok"] = not res["errors"]


class Licence(Stage):
    name = "licence"

    def plan(self, ctx, L, lang):
        b = L.build_dir(lang)
        return {"gate": "v2", "opt_in": ctx.cfg.get("licence", {}).get("opt_in", []),
                "voice_clean": voice_clean_cfg(ctx.cfg)["enabled"]}, \
            [b / "master.mp4", b / "voice-engine.json", b / "assets.json", *_seg_wavs(L, lang)], [b / "licences.json"]

    def run(self, ctx, L, lang, log):
        b = L.build_dir(lang)
        eng = _read_json(b / "voice-engine.json").get("engine") or "drama3"
        d = ctx.cfg["engines"]["voice"].get(eng) or {}
        recs = [{"path": str(w.relative_to(L.dir)), "licence": d.get("licence", "unknown"),
                 "source_url": VOICE_SOURCES.get(eng) or d.get("source_url", ""), "commercial_ok": True, "engine": eng}
                for w in _seg_wavs(L, lang)]
        if voice_clean_cfg(ctx.cfg)["enabled"]:
            recs.append({"path": str((b / "voice-clean").relative_to(L.dir)), "licence": "MIT", "commercial_ok": True,
                         "source_url": "https://huggingface.co/ResembleAI/resemble-enhance", "engine": "resemble-enhance",
                         "note": "denoiser only; code and weights MIT (checked 2026-12-14)"})
        recs.append({"path": str((b / "render.mp4").relative_to(L.dir)), "licence": "MIT",
                     "source_url": "https://github.com/ManimCommunity/manim", "commercial_ok": True,
                     "engine": "manim", "note": "rendered from our own scene code"})
        for w in _demo_wavs(L, lang):
            recs.append({"path": str(w.relative_to(L.dir)), "licence": "own-synthesis",
                         "source_url": "pipeline/sound/recipe.py", "commercial_ok": True, "engine": "numpy+pedalboard",
                         "note": "synthesised by our code; Pedalboard (GPLv3) is a tool, its licence does not cover output audio"})
        mjson = L.build_dir(lang) / ".stamps" / "music.json"
        if (L.build_dir(lang) / "music.wav").exists():
            eng = json.loads(mjson.read_text(encoding="utf-8")).get("info", {}).get("engine", "pad") if mjson.exists() else "pad"
            recs.append({"path": "build/" + lang + "/music.wav", "commercial_ok": True, "engine": eng,
                         **music_licence(eng)})
        sj = L.build_dir(lang) / "sfx.json"
        lib_idx = {}
        from sound import sfxlib
        if (config.ROOT / "library").is_dir():                       # builds this PC's index on first use
            lib_idx = {r["path"]: r for r in sfxlib.load().get("files", [])}
        for p_ in sorted({x["path"] for x in (json.loads(sj.read_text(encoding="utf-8")) if sj.exists() else [])}):
            norm = p_.replace(chr(92), "/")
            side = _read_json(Path(p_ + ".licence.json"))
            if "/library/" not in norm:
                if not side:                              # the built-in procedural sounds (or a variation of one)
                    recs.append({"path": p_, "commercial_ok": True, "licence": "own-synthesis",
                                 "source_url": "pipeline/sound/sfx.py"})
                    continue
                r = side                                  # a variation of a library or generated sound: its sidecar
            else:
                rel = norm.split("/library/", 1)[1]
                if rel.startswith("sfx/generated/"):      # made by a model: only its own licence file counts
                    r = side or {"licence": "unknown", "commercial_ok": False, "source_url": "",
                                 "note": "generated sound without its .licence.json"}
                else:
                    r = lib_idx.get(rel) or side
            credit = r.get("credit_line") if r.get("attribution_required", True) is not False else None
            recs.append({"path": p_, "commercial_ok": r.get("commercial_ok", True),
                         "licence": r.get("licence") or "royalty-free-library",
                         "source_url": r.get("source_url") or "library/LICENCE.json",
                         **({"engine": r["engine"]} if r.get("engine") else {}),
                         **({"credit_line": credit, "attribution_required": True} if credit else {})})
        for a in _read_json(b / "assets.json").get("records", []):      # icons, photos, models, overlay clips
            recs.append({k: v for k, v in a.items() if k in ("path", "licence", "source_url", "commercial_ok", "engine",
                                                             "note", "attribution_required", "credit_line")})
        for extra in L.spec.get("licences", []):
            recs.append(extra)
        (b / "licences.json").write_text(json.dumps({"records": recs}, indent=2, ensure_ascii=False), encoding="utf-8")
        result = licence_gate.check(str(b))
        log(f"licence: {result['ok']} ok, {result['fail']} denied")
        if result["exit_code"]:
            raise RuntimeError("licence gate: " + "; ".join(f"{x['path']}: {x['reason']}" for x in result["denied"]))
        return {"records": result["records"]}


def _read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _read_ok(path: Path) -> bool:
    """True when a QA file is missing or passed."""
    try:
        return bool(json.loads(path.read_text(encoding="utf-8")).get("ok", True))
    except (OSError, json.JSONDecodeError):
        return True


class Package(Stage):
    """Publish-ready folder per platform (playbook M8 phase A): video, captions .srt, cover,
    title, description (sources + disclosure line), hashtags, flags.json. Uploading stays manual
    (or API, once audited) after the owner's spot-check."""
    name = "package"

    def plan(self, ctx, L, lang):
        from publish import disclosure
        b = L.build_dir(lang)
        pub = ctx.cfg.get("publishing", {})
        params = {"profiles": list(config.profiles(ctx.cfg, ctx.topic.get("profiles"))), "flags": pub.get("flags"),
                  "disclosure": pub.get("disclosure_line", {}).get(lang), "youtube": pub.get("youtube"),
                  "disclosure_cloned": (pub.get("disclosure_line_cloned") or {}).get(lang),
                  "narrator": disclosure.narrator_id(ctx.cfg, L.dir, lang),
                  "captions": {"max_chars": 42, "max_lines": 2, "word_timing": "asr", **ctx.cfg.get("captions", {})}}
        outs = [ctx.out_dir / "publish" / f"{L.id}-{lang}" / "package.json"]
        return params, [b / "master.mp4", b / "timing.json", L.script_file(lang), b / "landscape.json",
                        owner_input.path(L.dir), L.dir / "voice.json"], outs

    @staticmethod
    def caption_cues(timing: dict, script: dict, words: dict | None, opts: dict) -> list[dict]:
        """Cues in video time. words: segment id -> word (start, end) times inside that take, or None."""
        from . import captions
        by_id = {s["id"]: s for s in script["segments"]}
        lead = timing.get("lead_in_s", 0.15)
        segs = []
        for t in timing["segments"]:
            start = t["start_s"] + lead
            w = (words or {}).get(t["id"])
            segs.append({"start": start, "end": start + t["speech_s"] + 0.1, "text": by_id[t["id"]]["narration"].strip(),
                         "words": [(start + a, start + b) for a, b in w] if w else None})
        return captions.cues(segs, opts.get("max_chars", 42), opts.get("max_lines", 2))

    def run(self, ctx, L, lang, log):
        params, ins, outs = self.plan(ctx, L, lang)
        script = L.script(lang)
        timing = json.loads(ins[1].read_text(encoding="utf-8"))
        d = outs[0].parent
        d.mkdir(parents=True, exist_ok=True)
        # captions: short cues (2 lines of 42 characters), timed by the narrator's words when faster-whisper is there
        from . import captions
        words = None
        if params["captions"].get("word_timing") == "asr":
            words = {s["id"]: captions.words_for(w, lang) for s, w in zip(script["segments"], _paced_wavs(L, lang)) if w.exists()}
            if not any(words.values()):
                words = None
                log("captions: timed by text length (install faster-whisper for word timing)")
        cs = self.caption_cues(timing, script, words, params["captions"])
        (d / f"{L.id}-{lang}.srt").write_text(captions.srt(cs), encoding="utf-8")
        (d / f"{L.id}-{lang}.vtt").write_text(captions.vtt(cs), encoding="utf-8")
        # video + cover (frame at the end of the first beat: the hook's key visual)
        video = d / f"{L.id}-{lang}.mp4"
        shutil.copy2(ins[0], video)
        video_h = None
        if _read_json(ins[3]).get("enabled") and (L.build_dir(lang) / "master-h.mp4").exists():
            video_h = Path(shutil.copy2(L.build_dir(lang) / "master-h.mp4", d / f"{L.id}-{lang}-h.mp4"))
        cover_t = max(0.5, timing["segments"][0]["fit_s"] - 0.3)
        subprocess.run([ctx.ffmpeg(), "-y", "-v", "error", "-ss", f"{cover_t:.2f}", "-i", str(ins[0]),
                        "-frames:v", "1", str(d / "cover.jpg")], check=True)
        # YouTube multi-language audio: the non-primary languages ship their full mix as an audio track to
        # add in Studio (Languages > add audio track) to the primary video, instead of a separate upload
        yt = ctx.cfg.get("distribution", {}).get("youtube", {})
        audio_track = None
        if yt.get("mode") == "multi_audio" and lang != yt.get("primary_language", "en"):
            audio_track = d / f"{L.id}-{lang}.audio.m4a"
            subprocess.run([ctx.ffmpeg(), "-y", "-v", "error", "-i", str(ins[0]), "-vn", "-c:a", "copy", str(audio_track)],
                           check=True)
        # text
        pk = script.get("packaging", {})
        title = pk.get("title") or script.get("title", L.id)
        sources = script.get("sources", [])
        desc = [pk.get("description") or (script.get("objectives") or [""])[0]]
        if sources:
            desc += ["", "Sources:" if lang == "en" else "Fuentes:"] + [f"- {u}" for u in sources]
        from publish import disclosure
        ai = disclosure.decide(ctx.cfg, script, params["narrator"], lang)
        if ai["line"]:
            desc += ["", ai["line"]]
        log(f"package: YouTube AI-use box {'YES: ' + '; '.join(ai['reasons']) if ai['tick'] else 'no'}")
        lj = L.build_dir(lang) / "licences.json"
        credits = sorted({r["credit_line"] for r in (json.loads(lj.read_text(encoding="utf-8"))["records"] if lj.exists() else [])
                          if r.get("credit_line")})
        if credits:                                   # sources that ask for attribution (library sidecars)
            desc += ["", "Credits: " + "; ".join(credits)]
        tags = [t if t.startswith("#") else f"#{t}" for t in pk.get("hashtags", [])][:3]
        (d / "title.txt").write_text(title, encoding="utf-8")
        (d / "description.txt").write_text("\n".join(desc) + ("\n\n" + " ".join(tags) if tags else ""), encoding="utf-8")
        checks = script.get("checks", {})
        owner = owner_input.status(L.dir)
        yt_kind = shorts.youtube_kind(float(timing.get("total_s") or 0),
                                      "horizontal" if video_h else L.spec.get("visuals", {}).get("orientation", "vertical"))
        if not owner["ok"]:
            log(f"package: {owner['summary']}")
        pkg = {"lesson": L.id, "language": lang, "title": title, "hashtags": tags, "video": video.name,
               "thumbnail_text": pk.get("thumbnail_text"), "thumbnail_prompt": pk.get("thumbnail_prompt"),
               **({"thumbnail_prompts": pk["thumbnail_prompts"]} if pk.get("thumbnail_prompts") else {}),
               "captions": f"{L.id}-{lang}.srt", "captions_vtt": f"{L.id}-{lang}.vtt",
               "video_horizontal": video_h.name if video_h else None, "cover": "cover.jpg", "platforms": params["profiles"],
               "youtube": {**(params["youtube"] or {}), "defaultLanguage": lang, "defaultAudioLanguage": lang},
               "flags": {**(params["flags"] or {}), "containsSyntheticMedia": ai["tick"]}, "ai_use": ai,
               "script_checks_ok": checks.get("ok", True),
               "owner_input": owner,
               "needs_attention": (not checks.get("ok", True)) or bool(checks.get("review_flags")) or not owner["ok"]
                                   or not _read_ok(L.build_dir(lang) / "qa.json") or bool(_voice_flags(L, lang)),
               "voice_flagged_lines": _voice_flags(L, lang),
               "youtube_audio_track": audio_track.name if audio_track else None,
               "youtube_format": yt_kind, "shorts_from_long": yt_kind == "long" and shorts.from_long(ctx.cfg),
               "status": "awaiting spot-check"}
        pkg = publish_state.write(outs[0], pkg)          # keeps review, thumbnails and Postiz ids from before
        if pkg.get("rebuilt_after_scheduling"):
            log("package: this video was already scheduled in Postiz; the scheduled post still uses the old upload")
        log(f"package: {d}")
        return {"folder": str(d), "needs_attention": pkg["needs_attention"]}


STAGE_OBJS = {s.name: s for s in (Voice(), Clean(), Demo(), Pace(), Timing(), Music(), Sfx(), Visuals(), Assemble(), Landscape(), Edit(), Deliver(), Qa(), Licence(), Package())}


# ----------------------------------------------------------------------------- runner
def _stream(cmd: list[str], log, cwd: Path | None = None, env: dict | None = None) -> None:
    log("$ " + " ".join(f'"{c}"' if " " in c else c for c in cmd))
    p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace")
    tail, last_error = [], ""
    for line in p.stdout:
        line = line.rstrip()
        log(line, echo=False)
        tail = (tail + [line])[-25:]
        if re.match(r"^\s*[A-Za-z_.]*(Error|Exception)\b.*:", line) or line.startswith("FAILED"):
            last_error = line.strip()
    if p.wait() != 0:
        head = f"{Path(cmd[0]).name} exited {p.returncode}" + (f": {last_error}" if last_error else "")
        raise RuntimeError(head + "\n" + "\n".join(tail))


def _voice_flags(L: Lesson, lang: str) -> list[str]:
    f = L.build_dir(lang) / "voice-check.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")).get("flagged", []) if f.exists() else []
    except ValueError:
        return []


TRANSIENT = re.compile(r"out of memory|CUDA error|cudaMalloc|timed? ?out|TimeoutExpired|Connection(Error| reset| refused)"
                       r"|WinError 32|being used by another process|HTTP Error 5\d\d|429|Temporary failure|gpu lock", re.I)


def _run_with_retries(st, ctx, L, lang, log, lock_path):
    """M7: a stage that fails for a passing reason (GPU memory, a file still locked, a network blip, a timeout)
    is tried again after a pause, qa.retries times (default 2: after 30 s and 120 s). Real errors fail at once."""
    tries = int(ctx.cfg.get("qa", {}).get("retries", 2))
    waits = [30, 120, 300]
    for n in range(tries + 1):
        try:
            if st.gpu:
                with gpu_lock(lock_path, log=log):
                    return st.run(ctx, L, lang, log)
            return st.run(ctx, L, lang, log)
        except Exception as e:                                          # noqa: BLE001
            if n >= tries or not TRANSIENT.search(f"{type(e).__name__}: {e}"):
                raise
            w = waits[min(n, len(waits) - 1)]
            log(f"retry {n + 1}/{tries} in {w}s after a passing error: {str(e).splitlines()[0][:200]}")
            _metric("retry", stage=st.name, lesson=L.id, lang=lang, error=str(e)[:200])
            time.sleep(w)


def _metric(kind: str, **fields):
    """Append one line to data/metrics.jsonl (M7 throughput and cost tracking)."""
    f = config.ROOT / "data" / "metrics.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("a", encoding="utf-8") as h:
        h.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "kind": kind, **fields}, ensure_ascii=False) + "\n")


class Logger:
    def __init__(self, path: Path, prefix: str):
        self.path, self.prefix = path, prefix
        path.parent.mkdir(parents=True, exist_ok=True)
        self.fh = open(path, "a", encoding="utf-8")
        self.fh.write(f"\n==== {time.strftime('%Y-%m-%d %H:%M:%S')}\n")

    def __call__(self, msg: str, echo: bool = True) -> None:
        self.fh.write(msg + "\n")
        self.fh.flush()
        if echo:
            print(f"  [{self.prefix}] {msg}", flush=True)

    def close(self):
        self.fh.close()


def _spot_check(ctx: Ctx, lessons: list[Lesson]) -> None:
    """out/publish/SPOT-CHECK.md: which packages the owner reviews before publishing
    (publishing.spot_check: first N of the series, a stable random sample, anything flagged)."""
    import hashlib
    sc = ctx.cfg.get("publishing", {}).get("spot_check", {})
    first, rate = int(sc.get("first_per_series", 3)), float(sc.get("sample_rate", 0.2))
    pub = ctx.out_dir / "publish"
    rows = []
    for i, L in enumerate(lessons):
        for lang in ctx.langs:
            f = pub / f"{L.id}-{lang}" / "package.json"
            if not f.exists():
                continue
            pkg = json.loads(f.read_text(encoding="utf-8"))
            h = int(hashlib.sha256(L.id.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
            why = []
            if i < first:
                why.append(f"first {first} of the series")
            if h < rate:
                why.append("random sample")
            if pkg.get("needs_attention"):
                why.append("flagged by the script checks or the fact-checker")
            rows.append((L.id, lang, why))
    if not rows:
        return
    lines = ["# Spot-check before publishing", "", "Review these, then upload (or approve in the GUI later).", ""]
    for lid, lang, why in rows:
        lines.append(f"- [{'x' if not why else ' '}] `{lid}-{lang}`: " + ("; ".join(why) if why else "no check needed"))
    (pub / "SPOT-CHECK.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def script_hash(script: dict) -> str:
    """What the owner approves: the spoken lines and the title. A rewrite after approval changes it."""
    import hashlib
    words = [script.get("title") or ""] + [(s.get("id"), (s.get("narration") or "").strip())
                                           for s in script.get("segments", [])]
    return hashlib.sha256(json.dumps(words, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def script_approved(topic: dict, L: "Lesson", lang: str) -> bool:
    """Topics made with "review the script first" build a lesson only once the owner approved this exact text."""
    if not topic.get("script_review"):
        return True
    try:
        sc = L.script(lang)
    except (OSError, ValueError, KeyError):
        return False
    ap = sc.get("approved") or {}
    return bool(ap) and ap.get("hash") == script_hash(sc)


def preview_segment(topic_dir: Path, lesson: str, lang: str, sid: str, log=print) -> Path:
    """Scene board: render one segment alone at low quality, with its voice take when there is one, into
    build/<lang>/board/<sid>.mp4, so a changed scene can be checked in seconds before the lesson is rebuilt.
    Uses the lesson's timing when it has been built (else the script's durations); pictures are prepared for
    that segment only."""
    cfg = config.load()
    topic_dir = topic_dir.resolve()
    topic, all_lessons = load_topic(topic_dir)
    L = next((x for x in all_lessons if x.id == lesson), None)
    if L is None:
        raise ValueError(f"no lesson {lesson}")
    if sid not in {s["id"] for s in L.script(lang)["segments"]}:
        raise ValueError(f"no segment {sid} in {lesson} {lang}")
    ctx = Ctx(cfg, topic_dir, topic, [lang], False, False)
    board = L.build_dir(lang) / "board"
    board.mkdir(parents=True, exist_ok=True)
    vis = STAGE_OBJS["visuals"]
    f, _, orient = vis._spec(L)
    if f != vis.GENERIC:
        raise ValueError(f"{lesson} has its own scene file ({f.name}); scene previews need the generic lesson scene")
    lg = Logger(L.build_dir(lang) / "logs" / "scene.log", f"{lesson} {lang} {sid}")
    try:
        man = prepare_assets(ctx, L, lang, lg, only=sid)
        man_file = board / f"assets-{sid}.json"
        man_file.write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
        found = vis.render(ctx, L, lang, lg, orient, board / "media", f"board_{sid}_{lang}", only=sid, quality="l",
                           assets=man_file)
    finally:
        lg.close()
    out = board / f"{sid}.mp4"
    take = next((w for s, w in zip(L.script(lang)["segments"], _paced_wavs(L, lang)) if s["id"] == sid), None)
    lead = float(_read_json(L.build_dir(lang) / "timing.json").get("lead_in_s", 0.15))
    if take is not None and take.exists():
        subprocess.run([ctx.ffmpeg(), "-y", "-v", "error", "-i", str(found), "-itsoffset", f"{lead:.3f}", "-i", str(take),
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", str(out)], check=True)
    else:
        shutil.copy2(found, out)
    log(f"scene board: {lesson} {lang} {sid} -> {out}")
    return out


def retake_lines(topic_dir: Path, lesson: str, lang: str, line_ids: list[str], log=print) -> dict:
    """Voice some lines again with a new seed, on the engine that voiced the lesson (one video, one voice).
    The old takes are kept beside them as <id>.prev-<time>.wav; if the engine fails they are put back.
    The next build picks the new takes up (pace, timing, mix and the rest rerun on their own)."""
    import random
    cfg = config.load()
    topic_dir = topic_dir.resolve()
    topic, all_lessons = load_topic(topic_dir)
    L = next((x for x in all_lessons if x.id == lesson), None)
    if L is None:
        raise ValueError(f"no lesson {lesson}")
    ids = {s["id"] for s in L.script(lang)["segments"]}
    bad = [i for i in line_ids if i not in ids]
    if bad or not line_ids:
        raise ValueError(f"unknown line(s): {', '.join(bad) or '(none given)'}")
    ctx = Ctx(cfg, topic_dir, topic, [lang], False, False)
    vd = L.voice_dir(lang)
    eng = _read_json(L.build_dir(lang) / "voice-engine.json").get("engine")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    aside = {}
    for sid in line_ids:
        w = vd / f"{sid}.wav"
        if w.exists():
            aside[sid] = vd / f"{sid}.prev-{stamp}.wav"
            os.replace(w, aside[sid])
    seed = int(_voice_engine(ctx)[1].get("seed", 123)) + random.randint(1, 10**6)
    lg = Logger(L.build_dir(lang) / "logs" / "retake.log", f"{lesson} {lang} retake")
    try:
        with gpu_lock(config.ROOT / ".zwork" / "gpu.lock", log=lg):
            STAGE_OBJS["voice"]._take(ctx, L, lang, lg, seed, eng)
        missing = [sid for sid in line_ids if not (vd / f"{sid}.wav").exists()]
        if missing:
            raise RuntimeError(f"the engine made no new take for {', '.join(missing)}")
    except Exception:
        for sid, old in aside.items():                       # never lose a take: the old one goes back
            if not (vd / f"{sid}.wav").exists():
                os.replace(old, vd / f"{sid}.wav")
        raise
    finally:
        lg.close()
    log(f"retake: {', '.join(line_ids)} voiced again (seed {seed}); old takes kept as *.prev-{stamp}.wav")
    return {"lines": line_ids, "seed": seed, "engine": eng, "kept": [str(p) for p in aside.values()]}


def build(topic_dir: Path, langs: list[str] | None = None, lessons: list[str] | None = None,
          stages: list[str] | None = None, force: bool = False, dry_run: bool = False) -> dict:
    cfg = config.load()
    topic_dir = topic_dir.resolve()
    topic, all_lessons = load_topic(topic_dir)
    langs = langs or topic.get("languages") or cfg.get("languages", ["en"])
    todo = [L for L in all_lessons if not lessons or L.id in lessons]
    run_stages = [s for s in STAGES if not stages or s in stages]
    ctx = Ctx(cfg, topic_dir, topic, langs, force, dry_run)
    lock_path = config.ROOT / ".zwork" / "gpu.lock"
    report = {"topic": topic.get("topic", topic_dir.name), "started": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "languages": langs, "stages": run_stages, "lessons": {}, "dry_run": dry_run}
    failed: set[tuple[str, str]] = set()
    waiting = {(L.id, lang) for L in todo for lang in langs if not script_approved(topic, L, lang)}
    for lid, lang in sorted(waiting):
        print(f"[{lid} {lang}] waiting: the script needs your approval first (GUI > Details > Script)")
    t_all = time.time()

    for sname in run_stages:
        st = STAGE_OBJS[sname]
        for L in todo:
            for lang in langs:
                entry = report["lessons"].setdefault(L.id, {}).setdefault(lang, {"stages": {}})
                if (L.id, lang) in waiting:
                    entry["stages"][sname] = {"status": "waiting"}
                    continue
                if (L.id, lang) in failed:
                    entry["stages"][sname] = {"status": "skipped"}
                    continue
                try:
                    params, ins, outs = st.plan(ctx, L, lang)
                except Exception as e:                                   # missing script etc.
                    entry["stages"][sname] = {"status": "failed", "error": f"plan: {e}"}
                    failed.add((L.id, lang))
                    print(f"[{L.id} {lang}] {sname}: FAILED (plan) {e}")
                    continue
                k = cache.key(sname, params, ins)
                stamp = cache.Stamp(L.build_dir(lang) / ".stamps" / f"{sname}.json")
                if not force and stamp.fresh(k, outs):
                    entry["stages"][sname] = {"status": "cached"}
                    print(f"[{L.id} {lang}] {sname}: up to date")
                    continue
                if dry_run:
                    entry["stages"][sname] = {"status": "would-run"}
                    print(f"[{L.id} {lang}] {sname}: would run")
                    continue
                print(f"[{L.id} {lang}] {sname}: running")
                log = Logger(L.build_dir(lang) / "logs" / f"{sname}.log", f"{L.id} {lang} {sname}")
                t0 = time.time()
                try:
                    info = _run_with_retries(st, ctx, L, lang, log, lock_path)
                    params, ins, outs = st.plan(ctx, L, lang)             # inputs may exist now (anchor)
                    if isinstance(info, dict) and info.get("retry"):   # a fallback: try the real engine next build
                        stamp.path.unlink(missing_ok=True)
                    else:
                        stamp.write(cache.key(sname, params, ins), outs, info)
                    entry["stages"][sname] = {"status": "ran", "seconds": round(time.time() - t0, 1), "info": info}
                    _metric("stage", stage=sname, lesson=L.id, lang=lang, seconds=round(time.time() - t0, 1), ok=True)
                except Exception as e:
                    log(traceback.format_exc(), echo=False)
                    entry["stages"][sname] = {"status": "failed", "seconds": round(time.time() - t0, 1),
                                              "error": str(e), "log": str(log.path)}
                    failed.add((L.id, lang))
                    print(f"[{L.id} {lang}] {sname}: FAILED: {str(e).splitlines()[0]}  (log: {log.path})")
                finally:
                    log.close()

    for L in todo:
        for lang in langs:
            e = report["lessons"][L.id][lang]
            e["ok"] = (L.id, lang) not in failed and (L.id, lang) not in waiting
            if (L.id, lang) in waiting:
                e["waiting"] = "script not approved yet"
            dj = L.build_dir(lang) / "deliver.json"
            if e["ok"] and dj.exists():
                d = json.loads(dj.read_text(encoding="utf-8"))
                e["output"] = d["file"]
                e["warnings"] = [f"{p}: {'; '.join(c['problems'])}" for p, c in d["profiles"].items() if not c["ok"]]
    report["ok"] = not failed and not waiting
    report["waiting"] = len(waiting)
    report["minutes"] = round((time.time() - t_all) / 60, 2)
    report["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    if not dry_run:
        _metric("build", topic=ctx.topic.get("topic"), lessons=len(todo), languages=len(langs),
                ok=not failed, failed=len(failed), minutes=report["minutes"])
    if not dry_run:
        _spot_check(ctx, [L for L in todo if any((L.id, lg) not in waiting for lg in langs)])
        try:                                          # every final video -> output/<topic>/ (core/outbox.py)
            from . import outbox
            ob = outbox.export_topic(cfg, topic_dir, report)
            for r in ob.get("exported", []):
                e = report["lessons"][r["lesson"]][r["lang"]]
                e["output"] = str(Path(r["folder"]) / r["files"]["video"])
                if not r["checks"]:
                    e["ready"] = e["output"]
            report["output"] = {"folder": ob.get("folder"), "exported": len(ob.get("exported", [])),
                                "flagged": ob.get("flagged", {}), "skipped": ob.get("skipped", {}),
                                "test": ob.get("test", False)}
            if ob.get("exported"):
                n_ok = len(ob["exported"]) - len(ob.get("flagged", {}))
                print(f"output: {len(ob['exported'])} video(s) in {ob['folder']} ({n_ok} passed their checks"
                      + (", test topic" if ob.get("test") else "") + "; see READY.md)")
        except Exception as e:                        # noqa: BLE001 - the copy never fails a finished build
            report["output"] = {"error": str(e)}
            print(f"output: could not copy the finished videos: {e}")
        ctx.out_dir.mkdir(parents=True, exist_ok=True)
        (ctx.out_dir / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report
