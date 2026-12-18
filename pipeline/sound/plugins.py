"""Real synthesizer plugins for audio demos: Surge XT (GPL-3, VST3) hosted by Pedalboard (GPL-3).

Why: the NumPy recipes in sound/recipe.py are the teaching reference ("this is what a saw through a low-pass
does"); a real synth lets a lesson say "and this is what an actual instrument sounds like" (an organ, an FM
electric piano, a synth brass stack). reports/3D AI assets and audio tools.md, "adopt first".

The script writer never names a plugin file or a raw patch: it picks a word from PATCHES (curated, plain-named
factory patches; some Surge factory names are not fit for the screen). This module is plain Python (no
pedalboard): the vocabulary, the checks, finding the plugin and patch files, and the JUCE state codec. The plugin
itself runs in a child process (sound/vst_render.py), so a plugin crash fails one demo, not the build.

Licences: Surge XT and its factory patches are GPL-3; Pedalboard is GPL-3. Audio rendered with them is output,
not a copy of the program (GNU GPL FAQ, "GPLOutput"), so demos are ours. Internal tooling, not distributed.

Patch loading: Surge saves its state as a "sub3" chunk; a factory .fxp is a 60-byte VST2 header + that same
chunk. Pedalboard's raw_state for a VST3 is "VC2!" + size + JUCE XML <VST3PluginState><IComponent>, where the
component state is written in JUCE's own base64 (MemoryBlock::toBase64Encoding). We swap the chunk in.
Surge applies a new patch on its audio thread, so the worker renders 0.25 s of silence before the notes.
"""

from __future__ import annotations

import json
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

WORKER = Path(__file__).with_name("vst_render.py")

# word -> (plugin, factory patch "Category/Name"). Words a script can use; checked on 2026-12-13 against
# Surge XT 1.3.4's patches_factory. "init" is Surge's default patch (a plain saw), nothing loaded.
PATCHES = {
    "init": ("surge-xt", None),
    "organ": ("surge-xt", "Keys/Organ 1"),
    "church organ": ("surge-xt", "Keys/Church"),
    "electric piano": ("surge-xt", "Keys/EP 1"),
    "fm electric piano": ("surge-xt", "Keys/DX EP"),
    "harpsichord": ("surge-xt", "Keys/Digi Harpsi"),
    "sub bass": ("surge-xt", "Basses/Sub 1"),
    "fm bass": ("surge-xt", "Basses/FM Bass 1"),
    "square bass": ("surge-xt", "Basses/Square Bass"),
    "classic lead": ("surge-xt", "Leads/Classic Lead 1"),
    "sync lead": ("surge-xt", "Leads/Sync Lead"),
    "sine lead": ("surge-xt", "Leads/Sine Lead"),
    "pwm lead": ("surge-xt", "Leads/Crisp PWM"),
    "synth brass": ("surge-xt", "Brass/Synth Brass 1"),
    "warm pad": ("surge-xt", "Pads/MKS-70 Warm Pad"),
    "fm pad": ("surge-xt", "Pads/FM Pad"),
    "bell pad": ("surge-xt", "Pads/Bell Pad"),
    "pluck": ("surge-xt", "Plucks/Nice Pluck 1"),
    "fm pluck": ("surge-xt", "Plucks/FM Pluck"),
    "music box": ("surge-xt", "Plucks/Magic Music Box"),
}

# plugin id -> where its VST3 and factory patches live (Windows install defaults; config overrides:
# engines.audio.plugins.<id>.vst3 / .patches in pipeline.local.json).
PLUGINS = {
    "surge-xt": {"vst3": "{common}/VST3/Surge Synth Team/Surge XT.vst3", "patches": "{programdata}/Surge XT/patches_factory",
                 "licence": "GPL-3.0", "source_url": "https://surge-synth-team.org/", "name": "Surge XT"},
}
PLAYS = ("chord", "arp", "sequence")
MAX_NOTES = 16
NOTE_RE = re.compile(r"^[A-Ga-g][#b]?-?\d$")


def check(src: dict) -> list[str]:
    """Problems with a {"type": "synth", ...} demo source (unknown patch, bad notes, bad play mode)."""
    errs = []
    if str(src.get("patch", "init")).lower() not in PATCHES:
        errs.append(f"synth patch {src.get('patch')!r} is not one of {', '.join(PATCHES)}")
    notes = src.get("notes")
    if not isinstance(notes, list) or not notes:
        errs.append("synth needs notes, e.g. [\"C3\", \"E3\", \"G3\"]")
    else:
        if len(notes) > MAX_NOTES:
            errs.append(f"synth plays at most {MAX_NOTES} notes")
        bad = [n for n in notes if not (isinstance(n, int) and 0 <= n <= 127) and not NOTE_RE.match(str(n))]
        if bad:
            errs.append(f"synth notes {bad[:3]} must look like C4, F#3 or Bb2")
    if src.get("play", "chord") not in PLAYS:
        errs.append(f"synth play {src.get('play')!r} is not one of {', '.join(PLAYS)}")
    if src.get("play") == "sequence":
        d = src.get("durations")
        if not isinstance(d, list) or len(d) != len(notes or []) or \
                not all(isinstance(v, (int, float)) and 0 < v <= 4 for v in d):
            errs.append("synth play sequence needs durations: one per note, seconds (0-4)")
    return errs


def events(src: dict, sr_dur: float | None = None) -> tuple[list[tuple[str, int, float]], float]:
    """MIDI events [("on"|"off", note, seconds)] and the clip length for a synth source.
    chord: all notes together, held to 80 % of dur. arp: one after another, evenly across dur.
    sequence: one after another with their own durations (dur = their sum + release)."""
    from sound.recipe import note_to_midi
    notes = [note_to_midi(n) for n in src["notes"]][:MAX_NOTES]
    dur = float(src.get("dur", 3.0))
    play = src.get("play", "chord")
    ev = []
    if play == "chord":
        hold = dur * 0.8
        ev = [("on", n, 0.0) for n in notes] + [("off", n, hold) for n in notes]
    elif play == "arp":
        step = dur * 0.8 / len(notes)
        for i, n in enumerate(notes):
            ev += [("on", n, i * step), ("off", n, (i + 0.9) * step)]
    else:
        t = 0.0
        for n, d in zip(notes, src["durations"]):
            ev += [("on", n, t), ("off", n, t + 0.92 * float(d))]
            t += float(d)
        dur = t + 0.6
    return ev, dur


def _expand(template: str) -> Path:
    common = os.environ.get("COMMONPROGRAMFILES", r"C:\Program Files\Common Files")
    pdata = os.environ.get("PROGRAMDATA", r"C:\ProgramData")
    return Path(template.replace("{common}", common).replace("{programdata}", pdata))


def _plugin_cfg(cfg: dict | None, plugin: str) -> dict:
    over = ((cfg or {}).get("engines", {}).get("audio", {}).get("plugins", {}) or {}).get(plugin, {})
    return {**PLUGINS[plugin], **{k: v for k, v in over.items() if k in ("vst3", "patches")}}


def vst3_file(bundle: Path) -> Path | None:
    """The loadable file of a VST3. Pedalboard cannot scan Surge XT's bundle folder on Windows ("unsupported
    plugin format"), but loads the module inside it: <bundle>/Contents/x86_64-win/<name>.vst3."""
    if bundle.is_file():
        return bundle
    inner = bundle / "Contents" / "x86_64-win" / bundle.name
    return inner if inner.is_file() else None


def find(plugin: str, cfg: dict | None = None) -> Path | None:
    p = _plugin_cfg(cfg, plugin)
    return vst3_file(_expand(p["vst3"]))


def patch_file(word: str, cfg: dict | None = None) -> Path | None:
    """The .fxp for a PATCHES word (None for "init"). Raises FileNotFoundError when the install lacks it."""
    plugin, rel = PATCHES[str(word).lower()]
    if rel is None:
        return None
    f = _expand(_plugin_cfg(cfg, plugin)["patches"]) / (rel + ".fxp")
    if not f.is_file():
        raise FileNotFoundError(f"{PLUGINS[plugin]['name']} patch {rel} not found ({f})")
    return f


# ---------------------------------------------------------------- JUCE state (no pedalboard needed)
_B64 = ".ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+"


def juce_b64_encode(data: bytes) -> str:
    """juce::MemoryBlock::toBase64Encoding: "<size>." then 6 bits per character, least significant bit first."""
    nbits = len(data) * 8
    out = []
    for i in range(0, nbits, 6):
        v = 0
        for k in range(6):
            p = i + k
            if p < nbits and data[p >> 3] >> (p & 7) & 1:
                v |= 1 << k
        out.append(_B64[v])
    return f"{len(data)}." + "".join(out)


def juce_b64_decode(s: str) -> bytes:
    size_s, body = s.split(".", 1)
    size = int(size_s)
    out = bytearray(size)
    pos = 0
    for ch in body:
        v = _B64.index(ch)
        for k in range(6):
            if pos >= size * 8:
                break
            if v >> k & 1:
                out[pos >> 3] |= 1 << (pos & 7)
            pos += 1
    return bytes(out)


def fxp_chunk(fxp: bytes) -> bytes:
    """The opaque program chunk of a VST2 .fxp (magic CcnK, type FPCh): bytes 60.. of the stated size."""
    if fxp[:4] != b"CcnK" or fxp[8:12] != b"FPCh":
        raise ValueError("not a chunk .fxp (CcnK/FPCh)")
    size = struct.unpack(">I", fxp[56:60])[0]
    chunk = fxp[60:60 + size]
    if len(chunk) != size:
        raise ValueError("truncated .fxp")
    return chunk


def with_component(raw_state: bytes, component: bytes) -> bytes:
    """Pedalboard VST3 raw_state with its <IComponent> replaced (keeps the controller state as it is)."""
    if raw_state[:4] != b"VC2!":
        raise ValueError("not a JUCE VST3 state (VC2!)")
    xml = raw_state[8:].rstrip(b"\0").decode("utf-8")
    new, n = re.subn(r"<IComponent>.*?</IComponent>", lambda m: f"<IComponent>{juce_b64_encode(component)}</IComponent>",
                     xml, count=1, flags=re.S)
    if not n:
        raise ValueError("state has no <IComponent>")
    xb = new.encode("utf-8")
    return b"VC2!" + struct.pack("<I", len(xb)) + xb + b"\0"


# ---------------------------------------------------------------- render (through the worker)
def job(src: dict, sr: int, cfg: dict | None = None) -> dict:
    """The worker's job: plugin file, patch file, MIDI events, length. Raises when the plugin is not installed."""
    word = str(src.get("patch", "init")).lower()
    plugin = PATCHES[word][0]
    vst = find(plugin, cfg)
    if not vst:
        raise FileNotFoundError(f"{PLUGINS[plugin]['name']} is not installed (looked in {_expand(PLUGINS[plugin]['vst3'])})")
    ev, dur = events(src)
    return {"vst3": str(vst), "patch": str(patch_file(word, cfg) or ""), "events": ev, "dur": dur, "sr": sr,
            "velocity": int(max(1, min(127, int(src.get("velocity", 100)))))}


def command(jobs_file: Path, python: str | None = None) -> list[str]:
    return [python or sys.executable, str(WORKER), str(jobs_file)]


def key(src: dict) -> str:
    """Identity of a synth source's sound (what the batch cache is keyed by)."""
    return json.dumps({k: src.get(k) for k in ("patch", "notes", "play", "durations", "dur", "velocity")},
                      sort_keys=True, default=str)


def render_many(srcs: list[dict], sr: int, work: Path, cfg: dict | None = None, timeout: int = 900,
                log=print) -> dict:
    """Render every synth source in ONE worker process. Returns {key(src): (2, n) float64}; a source that could
    not be rendered is missing from the result (the recipe falls back to its oscillators for it)."""
    from sound.recipe import read_wav
    work.mkdir(parents=True, exist_ok=True)
    jobs, keys = [], []
    for i, src in enumerate(srcs):
        k = key(src)
        if k in keys:
            continue
        try:
            jobs.append({**job(src, sr, cfg), "out": str(work / f"synth-{i:02d}.wav")})
            keys.append(k)
        except (FileNotFoundError, KeyError, ValueError) as e:
            log(f"synth: {src.get('patch')!r} not rendered ({e})")
    if not jobs:
        return {}
    jf = work / "synth-jobs.json"
    jf.write_text(json.dumps({"jobs": jobs}), encoding="utf-8")
    for j in jobs:
        Path(j["out"]).unlink(missing_ok=True)
    try:
        r = subprocess.run(command(jf), capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout)
        for line in (r.stderr or "").strip().splitlines()[-4:]:
            log(f"synth: {line}")
    except (subprocess.SubprocessError, OSError) as e:
        log(f"synth: worker failed ({e})")
    out = {}
    for k, j in zip(keys, jobs):
        if Path(j["out"]).is_file():
            x, got_sr = read_wav(Path(j["out"]))
            if got_sr == sr:
                out[k] = x
    return out


def render(src: dict, sr: int, work: Path, cfg: dict | None = None, timeout: int = 300):
    """One synth source with the real plugin: (2, n) float64 at sr. Raises when it could not be rendered."""
    job(src, sr, cfg)                                   # raises the real reason (not installed, patch missing)
    got = render_many([src], sr, work, cfg, timeout, log=lambda m: None)
    if key(src) not in got:
        raise RuntimeError("synth not rendered (plugin missing, crashed or silent)")
    return got[key(src)]


def record(src: dict) -> dict:
    """Licence note for a demo made with a plugin (goes into the demo's .json beside the WAV)."""
    plugin, rel = PATCHES[str(src.get("patch", "init")).lower()]
    p = PLUGINS[plugin]
    return {"engine": plugin, "patch": rel or "init", "licence": p["licence"], "source_url": p["source_url"],
            "commercial_ok": True, "note": f"rendered with {p['name']} via Pedalboard (GPL tools; the audio is ours)"}
