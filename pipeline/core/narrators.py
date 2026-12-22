"""Named narrators: the channel voice per language, chosen from the voices in library/voices/<lang>/.

Guide: NARRATOR_GUIDE.md (this folder). Step card: NARRATOR_STEP_CARD.md.

A narrator is <name>.wav (the reference take Drama 3 clones) plus <name>.txt (its exact transcript) in
library/voices/<lang>/. "anchor" is the original channel narrator (anchor.wav, made with `vc narrator --pick`).
engines.voice.narrator.<lang> picks one for every video in that language; unset or "anchor" = anchor.wav.
Set it with `vc narrator --use joseph` or in GUI Settings (both write pipeline.local.json). Choosing a voice sets it
for every language at once (the owner's choice, 2026-12-21; see everywhere()).

Every voice has an id "<its language>/<name>" (en/anchor, es/anchor, es/joseph). Any voice can be chosen for any
language (the owner's choice, 2026-12-20): a plain name means that language's own voice, "es/joseph" for English
means the Spanish take reads English, and its accent carries over. The GUI plays a 10 s sample of every voice in
Spanish and in English (library/voices/samples/, made by `vc narrator --samples`) so the owner hears it first.

A chosen narrator whose files are missing is an error, never a silent fall back to another voice: a topic
must not mix two narrators.

`vc narrator --lang es --import take.wav --name joseph` turns a recorded take into a narrator: silence trimmed
from both ends, mono 44.1 kHz 16-bit, transcript from faster-whisper on this PC (or --text). A narrator that
already has that name is moved to library/voices/<lang>/old/ first, never overwritten, so a better take can
replace the voice later and the old one stays.

Recordings of a real person (the owner's own voice) stay on the owner's PCs: *.wav is ignored by git except the
anchor.wav files, and library/voices/*/old/ is ignored too. Never send them to an outside service.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import time
from pathlib import Path

from . import config

NAME = re.compile(r"[a-z0-9][a-z0-9_-]{0,31}")
CHANNEL = "anchor"
MIN_S, MAX_S = 10.0, 30.0           # Fish Audio cloning guidance (10 s at least) and the Drama 3 context budget


def voices_dir(cfg: dict, lang: str) -> Path:
    """library/voices/<lang>/: where the channel anchor of that language lives."""
    anchors = cfg["engines"]["voice"]["drama3"].get("anchors", {})
    rel = anchors.get(lang) or anchors.get("default", "library/voices/<lang>/anchor.wav").replace("<lang>", lang)
    return config.local(rel).parent


def channel_anchor(cfg: dict, lang: str) -> Path:
    anchors = cfg["engines"]["voice"]["drama3"].get("anchors", {})
    rel = anchors.get(lang) or anchors.get("default", "library/voices/<lang>/anchor.wav").replace("<lang>", lang)
    return config.local(rel)


def selected(cfg: dict, lang: str) -> str:
    """The narrator chosen for lang (engines.voice.narrator.<lang>), "anchor" when none is: a name in lang's own
    folder, or a voice id "<lang>/<name>" from another language."""
    name = ((cfg.get("engines", {}).get("voice", {}).get("narrator") or {}).get(lang)) or CHANNEL
    return str(name)


def split(value: str, lang: str) -> tuple[str, str]:
    """("es", "joseph") from "es/joseph"; a plain name belongs to lang. Raises on anything else."""
    ref, _, name = str(value).rpartition("/")
    ref = ref or lang
    if not (re.fullmatch(r"[a-z]{2}", ref) and NAME.fullmatch(name)):
        raise RuntimeError(f"engines.voice.narrator.{lang} = {value!r} is not a narrator name")
    return ref, name


def _ready_names(cfg: dict, lang: str) -> list[str]:
    out = []
    a = channel_anchor(cfg, lang)
    if a.exists() and a.with_suffix(".txt").exists():
        out.append(CHANNEL)
    d = voices_dir(cfg, lang)
    if d.is_dir():
        for w in sorted(d.glob("*.wav")):
            if w.stem != CHANNEL and NAME.fullmatch(w.stem) and w.with_suffix(".txt").exists():
                out.append(w.stem)
    return out


def choices(cfg: dict, lang: str) -> list[str]:
    """Narrators ready for lang: its own ("anchor" first, then every <name>.wav with its .txt), then the voices of
    the other languages as "<their lang>/<name>"."""
    own = _ready_names(cfg, lang)
    return own + [v["id"] for v in voices(cfg) if v["lang"] != lang]


def languages(cfg: dict) -> list[str]:
    """Languages with a voices folder or in cfg.languages, en and es first."""
    out = list(dict.fromkeys(["en", "es", *cfg.get("languages", [])]))
    root = voices_dir(cfg, "xx").parent
    if root.is_dir():
        out += [d.name for d in sorted(root.iterdir()) if d.is_dir() and re.fullmatch(r"[a-z]{2}", d.name)
                and d.name not in out]
    return out


def voices(cfg: dict) -> list[dict]:
    """Every ready voice: {id, lang, name, file}."""
    return [{"id": f"{lang}/{n}", "lang": lang, "name": n, "file": _file(cfg, lang, n)}
            for lang in languages(cfg) for n in _ready_names(cfg, lang)]


def _file(cfg: dict, ref: str, name: str) -> Path:
    return channel_anchor(cfg, ref) if name == CHANNEL else voices_dir(cfg, ref) / f"{name}.wav"


def path(cfg: dict, lang: str) -> Path:
    """The reference take every line of lang is cloned from. Raises when a chosen narrator is missing."""
    value = selected(cfg, lang)
    ref, name = split(value, lang)
    w = _file(cfg, ref, name)
    if name == CHANNEL and ref == lang:
        return w
    if not (w.exists() and w.with_suffix(".txt").exists()):
        raise RuntimeError(f"narrator '{value}' for {lang} is chosen but {w.name} and {w.stem}.txt are not in "
                           f"{w.parent}: import it with vc narrator --lang {ref} --import <take.wav> --name {name}, "
                           f"or go back to the channel voice with vc narrator --lang {lang} --use anchor")
    return w


def normalize(value: str, lang: str) -> str:
    """"es/joseph" chosen for es is stored as "joseph" (its own folder); other values unchanged."""
    ref, _, name = str(value).rpartition("/")
    return name if ref == lang else str(value)


def everywhere(cfg: dict, value: str, lang: str = "en") -> dict[str, str]:
    """One voice for every language: {lang: narrator}. value is a voice id, or a plain name looked for in lang first.
    Where a named narrator has a take of their own in a language, that take reads it (same person, no accent)."""
    vid = str(value) if "/" in str(value) else owner_take(cfg, str(value), lang)
    ready = [v["id"] for v in voices(cfg)]
    ref, _, name = (vid or "").rpartition("/")
    ref = ref or lang
    if f"{ref}/{name}" not in ready:
        raise ValueError(f"no narrator '{value}'; ready: {', '.join(ready) or 'none'}")
    more = cfg["engines"]["voice"].get("qwen3-tts", {}).get("languages") or {}       # languages a topic could add
    return {x: name if x == ref or (name != CHANNEL and f"{x}/{name}" in ready) else f"{ref}/{name}"
            for x in dict.fromkeys([*languages(cfg), *more])}


def in_use(cfg: dict) -> str | None:
    """The voice id that reads every language, or None when languages still have different voices."""
    ids = ["/".join(split(selected(cfg, x), x)) for x in cfg.get("languages", [])]
    names = {i.rpartition("/")[2] for i in ids}
    return ids[0] if len(set(ids)) == 1 or (len(names) == 1 and CHANNEL not in names) else None


def set_selected(name: str, lang: str = "en", cfg: dict | None = None) -> Path:
    """Write the voice for every language into this PC's pipeline.local.json (keeps every other key)."""
    picks = everywhere(cfg or config.load(), name, lang)
    return _write_local(lambda local: local.setdefault("engines", {}).setdefault("voice", {})
                        .setdefault("narrator", {}).update(picks))


def trim_cmd(src: Path, dst: Path, pad_s: float = 0.15) -> list[str]:
    """ffmpeg: silence off both ends (keeping pad_s), mono 44.1 kHz 16-bit."""
    edge = (f"silenceremove=start_periods=1:start_duration=0:start_threshold=-45dB:start_silence={pad_s}")
    return ["ffmpeg", "-v", "error", "-y", "-i", str(src),
            "-af", f"{edge},areverse,{edge},areverse",
            "-ac", "1", "-ar", "44100", "-sample_fmt", "s16", str(dst)]


def seconds(wav: Path) -> float:
    import wave
    with wave.open(str(wav), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def set_aside(cfg: dict, lang: str, name: str) -> list[Path]:
    """Move <name>.wav/.txt to library/voices/<lang>/old/ with a time stamp. Returns the moved files."""
    d = voices_dir(cfg, lang)
    old = d / "old"
    moved = []
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for ext in (".wav", ".txt"):
        f = d / f"{name}{ext}"
        if f.exists():
            old.mkdir(parents=True, exist_ok=True)
            dst = old / f"{name}-{stamp}{ext}"
            shutil.move(str(f), str(dst))
            moved.append(dst)
    return moved


def transcribe(wav: Path, lang: str, size: str = "medium") -> str:
    """faster-whisper on this PC (never a web service). Raises when it can't load."""
    from . import qa
    m = qa.asr_model(size)
    if m is None:
        raise RuntimeError(f"speech recognition not available ({qa.asr_missing(size)}); pass --text instead")
    segs, _ = m.transcribe(qa._audio16k(wav), language=lang, beam_size=5)
    return " ".join(s.text.strip() for s in segs).strip()


def import_take(cfg: dict, lang: str, name: str, src: Path, text: str | None = None,
                asr_size: str = "medium", run=subprocess.run, asr=transcribe) -> dict:
    """Make library/voices/<lang>/<name>.wav + .txt from a recorded take. The old narrator of that name is set
    aside first. Returns {wav, txt, seconds, text, set_aside, warnings}."""
    if name == CHANNEL or not NAME.fullmatch(name or ""):
        raise ValueError(f"narrator name: lower-case letters, digits, - or _ (not '{CHANNEL}')")
    src = Path(src)
    if not src.exists():
        raise FileNotFoundError(src)
    d = voices_dir(cfg, lang)
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / f".{name}.import.wav"
    r = run(trim_cmd(src, tmp), capture_output=True, text=True)
    if getattr(r, "returncode", 0):
        raise RuntimeError(f"ffmpeg could not read {src.name}: {(getattr(r, 'stderr', '') or '').strip()[:200]}")
    try:
        said = (text or "").strip() or asr(tmp, lang, asr_size)
        if not said:
            raise RuntimeError("the transcript is empty: pass --text with the words of the take")
        dur = seconds(tmp)
        moved = set_aside(cfg, lang, name)
        wav = d / f"{name}.wav"
        tmp.replace(wav)
    finally:
        if tmp.exists():
            tmp.unlink()
    txt = wav.with_suffix(".txt")
    txt.write_text(said, encoding="utf-8")
    warn = []
    if dur < MIN_S:
        warn.append(f"the take is {dur:.1f} s; Drama 3 clones better from {MIN_S:.0f} s or more")
    if dur > MAX_S:
        warn.append(f"the take is {dur:.1f} s; over {MAX_S:.0f} s it may not fit Drama 3's context with the "
                    "lines before each new line: cut the best 20-25 s")
    return {"wav": wav, "txt": txt, "seconds": round(dur, 2), "text": said, "set_aside": moved, "warnings": warn}


# ----------------------------------------------------------------------------- the owner's own voice
def owner_voice(cfg: dict) -> dict:
    """engines.voice.owner_voice: {"name": "joseph", "approved_at": null | "YYYY-MM-DD..."}."""
    return dict(cfg.get("engines", {}).get("voice", {}).get("owner_voice") or {})


def owner_take(cfg: dict, name: str, lang: str) -> str | None:
    """The voice id to read `lang` with: the owner's take in that language if there is one, else his take in
    another language (its accent carries over), Spanish first. None when no take is ready."""
    if name in _ready_names(cfg, lang):
        return name
    for ref in ["es", *[x for x in languages(cfg) if x not in ("es", lang)]]:
        if name in _ready_names(cfg, ref):
            return f"{ref}/{name}"
    return None


def _write_local(update) -> Path:
    import json
    p = config.ROOT / "config" / "pipeline.local.json"
    local = json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else {}
    update(local)
    p.write_text(json.dumps(local, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return p


def approve(name: str, langs: list[str], cfg: dict | None = None, when: str | None = None) -> dict:
    """The owner approved the listen test: his cloned voice reads every video in `langs`. Records approved_at and
    sets engines.voice.narrator.<lang> in this PC's pipeline.local.json. Refused when no take of his is ready.
    Returns {lang: voice id}."""
    cfg = cfg or config.load()
    if not NAME.fullmatch(name or "") or name == CHANNEL:
        raise ValueError("give the owner's narrator name, e.g. joseph")
    picks = {}
    for lang in langs:
        if not re.fullmatch(r"[a-z]{2}", lang or ""):
            raise ValueError("bad language")
        v = owner_take(cfg, name, lang)
        if v is None:
            raise ValueError(f"no take of '{name}' is ready on this PC: import it first with "
                             f"vc narrator --lang es --import <take.wav> --name {name}")
        picks[lang] = v
    when = when or time.strftime("%Y-%m-%dT%H:%M:%S")

    def upd(local):
        voice = local.setdefault("engines", {}).setdefault("voice", {})
        ov = voice.setdefault("owner_voice", {})
        ov.update(name=name, approved_at=when, languages={**(ov.get("languages") or {}), **picks})
        voice.setdefault("narrator", {}).update(picks)
    _write_local(upd)
    return picks


def revoke(langs: list[str] | None = None) -> list[str]:
    """Back to the generated channel anchor for `langs` (default: every language the approval covered)."""
    cfg = config.load()
    ov = owner_voice(cfg)
    langs = langs or list((ov.get("languages") or {}).keys()) or ["en", "es"]

    def upd(local):
        voice = local.setdefault("engines", {}).setdefault("voice", {})
        nar = voice.setdefault("narrator", {})
        for lang in langs:
            nar[lang] = CHANNEL
        o = voice.setdefault("owner_voice", {})
        left = {k: v for k, v in (o.get("languages") or {}).items() if k not in langs}
        o["languages"] = left
        if not left:
            o["approved_at"] = None
    _write_local(upd)
    return langs


# ----------------------------------------------------------------------------- 10 s samples for the GUI
SAMPLE_TEXT = {
    "es": ("El sonido es una onda de presión: el aire se aprieta y se afloja muy rápido. "
           "Cuando esa onda llega a tu oído, la escuchas como música, como voz o como ruido."),
    "en": ("Sound is a pressure wave: the air squeezes and relaxes very quickly. "
           "When that wave reaches your ear, you hear it as music, as a voice, or as noise."),
}
SAMPLE_S = 10.0


def samples_dir(cfg: dict) -> Path:
    return voices_dir(cfg, "xx").parent / "samples"


def sample_file(cfg: dict, voice_id: str, lang: str) -> Path:
    ref, name = split(voice_id, lang)
    return samples_dir(cfg) / f"{ref}-{name}.{lang}.wav"


def _hash(p: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    for f in (p, p.with_suffix(".txt")):
        h.update(f.read_bytes() if f.exists() else b"")
    return h.hexdigest()[:16]


def sample_ready(cfg: dict, voice_id: str, lang: str) -> bool:
    """The sample exists and was made from the voice's current take (a replaced take needs a new sample)."""
    ref, name = split(voice_id, lang)
    f = sample_file(cfg, voice_id, lang)
    side = f.with_suffix(".json")
    if not (f.exists() and side.exists()):
        return False
    try:
        import json
        return json.loads(side.read_text(encoding="utf-8")).get("take") == _hash(_file(cfg, ref, name))
    except (OSError, ValueError):
        return False


def samples_todo(cfg: dict) -> list[tuple[dict, str]]:
    """(voice, language) pairs whose sample is missing or out of date, for every voice in es and en."""
    return [(v, lang) for v in voices(cfg) for lang in SAMPLE_TEXT if not sample_ready(cfg, v["id"], lang)]


def sample_cut_cmd(src: Path, dst: Path) -> list[str]:
    """ffmpeg: at most SAMPLE_S seconds, short fade out, loudness evened so voices compare fairly."""
    fade = SAMPLE_S - 0.3
    return ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-t", f"{SAMPLE_S}",
            "-af", f"afade=t=out:st={fade}:d=0.3,loudnorm=I=-16:TP=-1.5",
            "-ac", "1", "-ar", "44100", "-sample_fmt", "s16", str(dst)]


def mark_sample(cfg: dict, voice_id: str, lang: str) -> None:
    import json
    ref, name = split(voice_id, lang)
    side = sample_file(cfg, voice_id, lang).with_suffix(".json")
    side.write_text(json.dumps({"voice": voice_id, "lang": lang, "take": _hash(_file(cfg, ref, name)),
                                "text": SAMPLE_TEXT[lang], "engine": "drama3"}, ensure_ascii=False), encoding="utf-8")


def sample_cmd(cfg: dict, voice: dict, script: Path, out_dir: Path, status: Path) -> list[str]:
    """drama3_voice.ps1 voicing the sample texts (one segment per language) cloned from voice["file"]."""
    from . import build
    d = cfg["engines"]["voice"]["drama3"]
    cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
           str(config.ROOT / "pipeline" / "engines" / "drama3_voice.ps1"),
           "-ScriptFile", str(script), "-OutDir", str(out_dir), "-Anchor", str(voice["file"]),
           "-StatusFile", str(status), "-Exe", str(config.local(d["runtime"])), "-Model", str(config.local(d["model"])),
           "-Seed", str(d.get("seed", 123)), "-CpuExpertLayers", str(d.get("cpu_expert_layers", 40))]
    ec = build._expert_cache(d)
    if ec:
        cmd += ["-ExpertCacheSlots", str(ec["slots"])] + (["-PinExperts"] if ec["pin"] else [])
    return cmd


def make_samples(cfg: dict, force: bool = False, log=print, run=subprocess.run) -> list[Path]:
    """Every missing or out-of-date 10 s sample (voice x es/en), one Drama 3 call per voice. Returns new files."""
    import json
    from .gpulock import gpu_lock
    todo = [(v, lang) for v in voices(cfg) for lang in SAMPLE_TEXT] if force else samples_todo(cfg)
    by_voice: dict[str, list[str]] = {}
    for v, lang in todo:
        by_voice.setdefault(v["id"], []).append(lang)
    made = []
    work = config.ROOT / ".zwork" / "narrator-samples"
    samples_dir(cfg).mkdir(parents=True, exist_ok=True)
    for v in voices(cfg):
        langs = by_voice.get(v["id"])
        if not langs:
            continue
        vdir = work / v["id"].replace("/", "-")
        if vdir.exists():
            shutil.rmtree(vdir)
        vdir.mkdir(parents=True)
        script = vdir / "samples.json"
        script.write_text(json.dumps({"segments": [{"id": lang, "narration": SAMPLE_TEXT[lang]} for lang in langs]},
                                     ensure_ascii=False), encoding="utf-8")
        status = vdir / "status.json"
        log(f"samples: {v['id']} in {', '.join(langs)}")
        with gpu_lock(config.ROOT / ".zwork" / "gpu.lock", log=log):
            run(sample_cmd(cfg, v, script, vdir / "out", status))
        try:
            ok = json.loads(status.read_text(encoding="utf-8-sig")).get("ok")
        except (OSError, ValueError):
            ok = False
        if not ok:
            log(f"samples: {v['id']} FAILED, see {status}")
            continue
        for lang in langs:
            dst = sample_file(cfg, v["id"], lang)
            r = run(sample_cut_cmd(vdir / "out" / f"{lang}.wav", dst), capture_output=True, text=True)
            if getattr(r, "returncode", 0) or not dst.exists():
                log(f"samples: {v['id']} {lang}: ffmpeg failed")
                continue
            mark_sample(cfg, v["id"], lang)
            made.append(dst)
    return made
