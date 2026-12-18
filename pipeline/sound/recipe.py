"""Render an audio-demo recipe to a WAV file: source -> envelope -> effect chain (with automation).

A recipe is plain JSON, so the script writer can emit it and the scene can draw it:

  {"source": {"type": "osc", "wave": "saw", "freq": 110, "dur": 3},
   "envelope": {"a": 0.01, "d": 0.2, "s": 0.7, "r": 0.3},
   "chain": [{"fx": "lowpass", "cutoff": [200, 4000]},      # [start, end] = sweep over the clip
             {"fx": "reverb", "room": 0.5, "mix": 0.25}],
   "compare": "dry_then_wet"}                                 # optional: play the dry source first

Sources: osc (sine, square, saw, triangle; freq may be [start, end]), noise (white, pink),
         chord (notes as Hz or names, wave), additive (partials [[ratio, amp], ...]),
         fm (carrier, ratio, index), file (path under library/),
         synth (a real instrument: Surge XT through Pedalboard, sound/plugins.py; patch, notes, play
                chord|arp|sequence). Without Surge XT it plays the same notes on saw oscillators.
Effects (Pedalboard where available, NumPy fallback for the filters):
  lowpass, highpass (cutoff), ladder (cutoff, resonance, mode), gain (db), distortion (drive_db),
  compressor (threshold_db, ratio, attack_ms, release_ms), limiter (threshold_db), chorus (rate, depth, mix),
  phaser (rate, depth, mix), delay (seconds, feedback, mix), reverb (room, damping, mix), bitcrush (bits),
  tremolo (rate, depth), pan (pos -1..1, stereo out).
Numbers given as [start, end] are automated linearly across the clip.
"""

from __future__ import annotations

import json
import math
import re
import wave
from pathlib import Path

import numpy as np

SR = 48000
BLOCK = 512

try:
    import pedalboard as pb
except ImportError:                      # filters still work without it
    pb = None

NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def note_hz(n) -> float:
    if isinstance(n, (int, float)):
        return float(n)
    m = re.fullmatch(r"([A-Ga-g])([#b]?)(-?\d)", str(n).strip())
    if not m:
        raise ValueError(f"bad note {n!r}")
    semis = NOTE[m.group(1).upper()] + {"#": 1, "b": -1, "": 0}[m.group(2)] + 12 * (int(m.group(3)) + 1)
    return 440.0 * 2 ** ((semis - 69) / 12)


def note_to_midi(n) -> int:
    """'C4' -> 60, 'F#3' -> 54, 'Bb4' -> 70 (same note syntax as note_hz)."""
    if isinstance(n, (int, float)):
        return int(n)
    m = re.fullmatch(r"([A-Ga-g])([#b]?)(-?\d)", str(n).strip())
    if not m:
        raise ValueError(f"bad note {n!r}")
    return NOTE[m.group(1).upper()] + {"#": 1, "b": -1, "": 0}[m.group(2)] + 12 * (int(m.group(3)) + 1)


def midi_to_name(m: int, flats: bool = False) -> str:
    names = ["C", "Db" if flats else "C#", "D", "Eb" if flats else "D#", "E", "F", "Gb" if flats else "F#", "G",
             "Ab" if flats else "G#", "A", "Bb" if flats else "A#", "B"]
    return f"{names[m % 12]}{m // 12 - 1}"


def ramp(v, n: int) -> np.ndarray:
    """A value or [start, end] as a per-sample array (exponential for frequencies > 0)."""
    if isinstance(v, (list, tuple)) and len(v) == 2:
        a, b = float(v[0]), float(v[1])
        if a > 0 and b > 0 and max(a, b) / min(a, b) > 4:
            return np.geomspace(a, b, n)
        return np.linspace(a, b, n)
    return np.full(n, float(v))


def _osc(wave_: str, freq: np.ndarray) -> np.ndarray:
    phase = 2 * np.pi * np.cumsum(freq) / SR
    if wave_ == "sine":
        return np.sin(phase)
    # band-limited by additive synthesis up to Nyquist (clean on spectrum displays)
    f0 = float(np.max(freq))
    kmax = max(1, int((SR / 2) / f0))
    out = np.zeros_like(phase)
    for k in range(1, kmax + 1):
        if wave_ == "saw":
            out += ((-1) ** (k + 1)) * np.sin(k * phase) / k
        elif wave_ == "square" and k % 2:
            out += np.sin(k * phase) / k
        elif wave_ == "triangle" and k % 2:
            out += ((-1) ** ((k - 1) // 2)) * np.sin(k * phase) / k ** 2
    scale = {"saw": 2 / np.pi, "square": 4 / np.pi, "triangle": 8 / np.pi ** 2}.get(wave_, 1)
    return out * scale


LAST_SYNTH: dict = {}        # what the last synth source used (plugin or fallback): render_to() records it
SYNTH_CACHE: dict = {}       # plugins.key(src) -> rendered audio, filled by prerender_synths()


def _cfg():
    try:
        from core import config
        return config.load()
    except Exception:                                      # noqa: BLE001 - tests, or no config: install defaults
        return None


def prerender_synths(recipes: list[dict], log=print) -> int:
    """Render every synth source of a lesson in one plugin process (Surge XT's ~30 s start is paid once).
    render()/render_to() then take them from SYNTH_CACHE. Returns how many were rendered."""
    import tempfile
    from sound import plugins
    srcs = [r.get("source") for r in recipes if (r.get("source") or {}).get("type") == "synth"]
    srcs = [s for s in srcs if not plugins.check(s) and plugins.key(s) not in SYNTH_CACHE]
    if not srcs:
        return 0
    with tempfile.TemporaryDirectory(prefix="vc-synth-") as tmp:
        got = plugins.render_many(srcs, SR, Path(tmp), _cfg(), log=log)
    SYNTH_CACHE.update(got)
    return len(got)


def _synth(spec: dict) -> np.ndarray:
    """A synth source: the real plugin (worker process), else the same notes on band-limited saws."""
    import tempfile
    from sound import plugins
    LAST_SYNTH.clear()
    try:
        x = SYNTH_CACHE.get(plugins.key(spec))
        if x is None:
            with tempfile.TemporaryDirectory(prefix="vc-synth-") as tmp:
                x = plugins.render(spec, SR, Path(tmp), _cfg())
            SYNTH_CACHE[plugins.key(spec)] = x
        LAST_SYNTH.update(plugins.record(spec))
        return x.mean(axis=0) if x.ndim == 2 else x      # mono like every other source (chain, visualizers)
    except Exception as e:                                 # noqa: BLE001 - not installed / crashed: still a sound
        ev, dur = plugins.events(spec)
        n = int(dur * SR)
        x = np.zeros(n)
        on = {}
        for kind, note, t in sorted(ev, key=lambda e: e[2]):
            if kind == "on":
                on[note] = t
            elif note in on:
                a, b = int(on.pop(note) * SR), min(n, int(t * SR))
                if b > a:
                    seg = _osc("saw", np.full(b - a, 440.0 * 2 ** ((note - 69) / 12)))
                    fade = min(len(seg) // 4, int(0.01 * SR))
                    if fade:
                        seg[:fade] *= np.linspace(0, 1, fade)
                        seg[-fade:] *= np.linspace(1, 0, fade)
                    x[a:b] += seg
        LAST_SYNTH.update({"engine": "fallback-saw", "note": f"synth unavailable ({e}); played on saw oscillators"})
        return x / max(1.0, float(np.max(np.abs(x))))


def source(spec: dict, root: Path | None = None) -> np.ndarray:
    t = spec.get("type", "osc")
    if t == "synth":
        return _synth(spec) * float(spec.get("amp", 0.5))
    dur = float(spec.get("dur", 3.0))
    n = int(dur * SR)
    rng = np.random.default_rng(int(spec.get("seed", 7)))
    if t == "osc":
        x = _osc(spec.get("wave", "sine"), ramp(spec.get("freq", 220), n))
    elif t == "noise":
        x = rng.standard_normal(n)
        if spec.get("color", "white") == "pink":
            X = np.fft.rfft(x)
            f = np.fft.rfftfreq(n, 1 / SR)
            X[1:] /= np.sqrt(f[1:])
            X[0] = 0
            x = np.fft.irfft(X, n)
        x /= np.max(np.abs(x)) + 1e-9
    elif t == "chord":
        x = sum(_osc(spec.get("wave", "sine"), np.full(n, note_hz(h))) for h in spec["notes"]) / len(spec["notes"])
    elif t == "additive":
        f0 = ramp(spec.get("freq", 220), n)
        x = np.zeros(n)
        for ratio, amp in spec["partials"]:
            x += float(amp) * np.sin(2 * np.pi * np.cumsum(f0 * float(ratio)) / SR)
    elif t == "fm":
        fc = ramp(spec.get("carrier", 220), n)
        fm = fc * float(spec.get("ratio", 1.0))
        idx = ramp(spec.get("index", 2.0), n)
        x = np.sin(2 * np.pi * np.cumsum(fc) / SR + idx * np.sin(2 * np.pi * np.cumsum(fm) / SR))
    elif t == "file":
        p = (root or Path(".")) / spec["path"]
        x = read_wav(p)[0]
        if x.ndim > 1:
            x = x.mean(axis=0)
        x = x[: n] if "dur" in spec else x
    else:
        raise ValueError(f"unknown source type {t!r}")
    return np.asarray(x, dtype=np.float64) * float(spec.get("amp", 0.5))


def envelope(x: np.ndarray, env: dict | None) -> np.ndarray:
    if not env:
        fade = min(len(x) // 4, int(0.01 * SR))           # click-free edges
        w = np.ones(len(x))
        w[:fade] = np.linspace(0, 1, fade)
        w[-fade:] = np.linspace(1, 0, fade)
        return x * w
    a, d, s, r = (float(env.get(k, v)) for k, v in (("a", 0.01), ("d", 0.1), ("s", 0.7), ("r", 0.2)))
    n = len(x)
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    ns = max(0, n - na - nd - nr)
    w = np.concatenate([np.linspace(0, 1, na, endpoint=False), np.linspace(1, s, nd, endpoint=False),
                        np.full(ns, s), np.linspace(s, 0, nr)])
    return x * np.pad(w, (0, max(0, n - len(w))))[:n]


def adsr_curve(env: dict, total: float, points: int = 200):
    """(t, amplitude) of the envelope, for drawing."""
    a, d, s, r = (float(env.get(k, v)) for k, v in (("a", 0.01), ("d", 0.1), ("s", 0.7), ("r", 0.2)))
    t = np.linspace(0, total, points)
    y = np.where(t < a, t / max(a, 1e-6),
        np.where(t < a + d, 1 - (1 - s) * (t - a) / max(d, 1e-6),
        np.where(t < total - r, s, s * np.clip((total - t) / max(r, 1e-6), 0, 1))))
    return t, y


# ----------------------------------------------------------------------------- effects
def _biquad_lp_hp(x, cutoff, kind, q=0.707):
    """Time-varying RBJ biquad, block-wise coefficients (NumPy fallback, also used for sweeps)."""
    y = np.zeros_like(x)
    z1 = z2 = 0.0
    for i in range(0, len(x), BLOCK):
        fc = float(np.clip(cutoff[min(i, len(cutoff) - 1)], 10, SR / 2 - 100))
        w0 = 2 * math.pi * fc / SR
        alpha = math.sin(w0) / (2 * q)
        c = math.cos(w0)
        if kind == "lowpass":
            b0, b1, b2 = (1 - c) / 2, 1 - c, (1 - c) / 2
        else:
            b0, b1, b2 = (1 + c) / 2, -(1 + c), (1 + c) / 2
        a0, a1, a2 = 1 + alpha, -2 * c, 1 - alpha
        b0, b1, b2, a1, a2 = b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0
        for j in range(i, min(i + BLOCK, len(x))):        # transposed direct form II
            xn = x[j]
            yn = b0 * xn + z1
            z1 = b1 * xn - a1 * yn + z2
            z2 = b2 * xn - a2 * yn
            y[j] = yn
    return y


def first(v) -> float:
    """Initial value of a number or a [start, end] automation."""
    return float(v[0]) if isinstance(v, (list, tuple)) else float(v)


def _pb_effect(fx: str, p: dict):
    if pb is None:
        raise RuntimeError(f"effect {fx!r} needs pedalboard (pip install pedalboard)")
    if fx == "ladder":
        mode = {"lpf24": pb.LadderFilter.Mode.LPF24, "hpf24": pb.LadderFilter.Mode.HPF24,
                "bpf24": pb.LadderFilter.Mode.BPF24}.get(p.get("mode", "lpf24"), pb.LadderFilter.Mode.LPF24)
        return pb.LadderFilter(mode=mode, cutoff_hz=1000, resonance=first(p.get("resonance", 0.3)))
    if fx == "distortion":
        return pb.Distortion(drive_db=20)
    if fx == "compressor":
        return pb.Compressor(threshold_db=first(p.get("threshold_db", -20)), ratio=first(p.get("ratio", 4)),
                             attack_ms=first(p.get("attack_ms", 5)), release_ms=first(p.get("release_ms", 100)))
    if fx == "limiter":
        return pb.Limiter(threshold_db=first(p.get("threshold_db", -1)))
    if fx == "chorus":
        return pb.Chorus(rate_hz=first(p.get("rate", 1.0)), depth=first(p.get("depth", 0.25)), mix=0.5)
    if fx == "phaser":
        return pb.Phaser(rate_hz=first(p.get("rate", 0.5)), depth=first(p.get("depth", 0.5)), mix=0.5)
    if fx == "delay":
        return pb.Delay(delay_seconds=first(p.get("seconds", 0.25)), feedback=first(p.get("feedback", 0.35)), mix=0.3)
    if fx == "reverb":
        return pb.Reverb(room_size=first(p.get("room", 0.5)), damping=first(p.get("damping", 0.5)),
                         wet_level=0.3, dry_level=0.7)
    if fx == "bitcrush":
        return pb.Bitcrush(bit_depth=first(p.get("bits", 8)))
    raise ValueError(f"unknown effect {fx!r}")


AUTOMATABLE = {"ladder": {"cutoff": "cutoff_hz", "resonance": "resonance"}, "distortion": {"drive_db": "drive_db"},
               "chorus": {"mix": "mix", "depth": "depth"}, "phaser": {"mix": "mix"}, "delay": {"mix": "mix", "feedback": "feedback"},
               "reverb": {"mix": "wet_level", "room": "room_size"}, "bitcrush": {"bits": "bit_depth"},
               "compressor": {"threshold_db": "threshold_db", "ratio": "ratio"}}


def apply(x: np.ndarray, chain: list[dict]) -> np.ndarray:
    """x is mono (n,) or stereo (2, n)."""
    n = x.shape[-1]
    for step in chain or []:
        fx = step.get("fx")
        if fx in ("lowpass", "highpass"):
            cut = ramp(step.get("cutoff", 1000), n)
            x = np.vstack([_biquad_lp_hp(ch, cut, fx, float(step.get("q", 0.707))) for ch in np.atleast_2d(x)]) \
                if x.ndim == 2 else _biquad_lp_hp(x, cut, fx, float(step.get("q", 0.707)))
        elif fx == "gain":
            x = x * 10 ** (ramp(step.get("db", 0), n) / 20)
        elif fx == "tremolo":
            rate, depth = float(step.get("rate", 5)), ramp(step.get("depth", 0.5), n)
            x = x * (1 - depth * (0.5 + 0.5 * np.sin(2 * np.pi * rate * np.arange(n) / SR)))
        elif fx == "pan":
            pos = ramp(step.get("pos", 0), n)
            mono = x.mean(axis=0) if x.ndim == 2 else x
            ang = (pos + 1) * np.pi / 4
            x = np.vstack([mono * np.cos(ang), mono * np.sin(ang)])
        else:
            plug = _pb_effect(fx, step)
            if fx == "distortion" and "drive_db" not in step:
                step = {**step, "drive_db": 20}
            auto = {k: ramp(step[k], n) for k in AUTOMATABLE.get(fx, {}) if k in step}
            if fx == "ladder" and "cutoff" not in auto:
                auto["cutoff"] = ramp(1000, n)
            sig = np.atleast_2d(x).astype(np.float32)
            out = np.zeros_like(sig)
            for i in range(0, n, BLOCK):
                for k, arr in auto.items():
                    val = float(arr[i])
                    if fx in ("chorus", "phaser", "delay", "reverb") and k == "mix":
                        val = float(np.clip(val, 0, 1))
                    setattr(plug, AUTOMATABLE[fx][k], val)
                out[:, i:i + BLOCK] = plug.process(sig[:, i:i + BLOCK], SR, reset=False)
            if fx in ("delay", "reverb"):                   # let tails ring out past the source
                tail = plug.process(np.zeros((sig.shape[0], int(SR * float(step.get("tail", 1.0)))), np.float32), SR, reset=False)
                out = np.concatenate([out, tail], axis=1)
                n = out.shape[-1]
            x = out[0] if x.ndim == 1 and out.shape[0] == 1 else out
    return x


def render(recipe: dict, root: Path | None = None) -> np.ndarray:
    dry = envelope(source(recipe.get("source", {}), root), recipe.get("envelope"))
    wet = apply(dry.copy(), recipe.get("chain", []))
    if recipe.get("compare") == "dry_then_wet":
        gap = np.zeros(int(0.4 * SR))
        if wet.ndim == 2:
            dry2 = np.vstack([dry, dry])
            gap2 = np.zeros((2, len(gap)))
            return np.concatenate([dry2, gap2, wet], axis=1)
        return np.concatenate([dry, gap, wet])
    return wet


def normalise_peak(x: np.ndarray, peak_db: float = -3.0) -> np.ndarray:
    p = float(np.max(np.abs(x))) or 1.0
    return x * (10 ** (peak_db / 20) / p)


def write_wav(path: Path, x: np.ndarray, sr: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    x = np.atleast_2d(x)
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2").T.copy()
    with wave.open(str(path), "wb") as w:
        w.setnchannels(pcm.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def read_wav(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path)) as w:
        sr, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    dt = {2: "<i2", 4: "<i4"}[sw]
    x = np.frombuffer(raw, dtype=dt).astype(np.float64) / (2 ** (8 * sw - 1))
    return x.reshape(-1, ch).T, sr


def keeps_level(recipe: dict) -> bool:
    """A demo whose chain sets a gain is about level ("now twice the amplitude", "10 dB higher"): its level must
    reach the viewer as written, so it is not normalised here, and the mix gives all such demos of a lesson one
    shared gain (core/audio.mix) instead of matching each to the voice, which made every step sound the same."""
    return any(isinstance(st, dict) and st.get("fx") == "gain" for st in recipe.get("chain") or [])


def display_gain(demo_dir: Path, sid: str) -> float:
    """How much the on-screen scope and spectrum scale a demo clip. Level demos (written level kept, see
    keeps_level) share one factor so the loudest of the lesson nearly fills the panel and the others keep their
    real proportion (twice the amplitude draws twice as tall); a level demo at -24 dBFS drawn raw was a flat line.
    Every other demo is already normalised: 1.0."""
    demo_dir = Path(demo_dir)

    def absolute(j):
        try:
            return json.loads(j.read_text(encoding="utf-8")).get("level") == "absolute"
        except (OSError, ValueError):
            return False
    if not absolute(demo_dir / f"{sid}.json"):
        return 1.0
    peaks = [float(np.max(np.abs(read_wav(j.with_suffix(".wav"))[0]))) for j in demo_dir.glob("*.json")
             if absolute(j) and j.with_suffix(".wav").exists()]
    top = max(peaks or [0.0])
    return 0.95 / top if top > 0 else 1.0


def render_to(recipe: dict, out: Path, root: Path | None = None) -> dict:
    x = render(recipe, root)
    absolute = keeps_level(recipe)
    if absolute:                                     # keep the written level; only stop it clipping
        peak = float(np.max(np.abs(x))) or 1.0
        x = x * min(1.0, 10 ** (-1.0 / 20) / peak)
    else:
        x = normalise_peak(x)
    write_wav(out, x)
    meta = {"seconds": round(x.shape[-1] / SR, 3), "channels": int(np.atleast_2d(x).shape[0]), "sr": SR}
    if absolute:
        meta["level"] = "absolute"
    if recipe.get("source", {}).get("type") == "synth" and LAST_SYNTH:
        meta["synth"] = dict(LAST_SYNTH)
    if recipe.get("compare") == "dry_then_wet":
        src = recipe.get("source", {})
        if src.get("type") == "synth":
            from sound import plugins
            dry_s = plugins.events(src)[1]
        else:
            dry_s = float(src.get("dur", 3.0))
        meta["wet_start_s"] = round(dry_s + 0.4, 3)
    out.with_suffix(".json").write_text(json.dumps({**meta, "recipe": recipe}, indent=1), encoding="utf-8")
    return meta
