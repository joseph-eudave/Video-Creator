"""Timing fit and voice mix, generalised from projects/fourier-30s (fit_timing.py, mux.py).

timing: each segment's slot = lead-in + speech + breath, never shorter than the
        animation it carries (segment field `min_s`).
mix:    each line laid at the start of its slot, EBU R128 to the target LUFS with a
        true-peak limiter, muxed with the render (H.264 + AAC).
"""

from __future__ import annotations

import json

import math
import re
import subprocess
import wave
from pathlib import Path

from . import encode

LEAD_IN = 0.15     # silence before each line
GAP = 0.35         # breath after each line
END_HOLD = 0.9     # last picture holds after the last word
TAIL = 0.12        # keep this much after the speech ends


def _run(cmd: list[str]) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace").stderr


def speech_end(ffmpeg: str, wav: Path) -> tuple[float, float]:
    err = _run([ffmpeg, "-hide_banner", "-nostats", "-i", str(wav), "-af",
                "silencedetect=noise=-40dB:d=0.2", "-f", "null", "-"])
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    if not m:
        raise RuntimeError(f"ffmpeg could not read {wav}")
    h, mi, s = m.groups()
    total = int(h) * 3600 + int(mi) * 60 + float(s)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    if starts and (len(ends) < len(starts) or abs(ends[-1] - total) < 0.05):
        return starts[-1], total
    return total, total


DEMO_GAP = 0.3      # silence between the narration and an audio demo that follows it


def absolute_demos(demo_dir: Path, ids: list[str]) -> list[str]:
    """Demos rendered at their written level (sound/recipe.keeps_level): their <id>.json says level absolute."""
    out = []
    for i in ids:
        try:
            if json.loads((Path(demo_dir) / f"{i}.json").read_text(encoding="utf-8")).get("level") == "absolute":
                out.append(i)
        except (OSError, ValueError):
            pass
    return out


def fit(ffmpeg: str, segments: list[dict], voice_dir: Path, demos: dict | None = None) -> dict:
    """demos: segment id -> {"seconds": clip length, "mode": "after" | "under"}.
    after: the demo plays alone once the line is spoken; under: it plays beneath the line."""
    out, t = [], 0.0
    demos = demos or {}
    for i, seg in enumerate(segments):
        end, length = speech_end(ffmpeg, voice_dir / f"{seg['id']}.wav")
        tail = END_HOLD if i == len(segments) - 1 else GAP
        row = {"id": seg["id"], "start_s": round(t, 3), "speech_s": round(end, 3), "file_s": round(length, 3)}
        need = LEAD_IN + end + tail
        d = demos.get(seg["id"])
        if d:
            if d.get("mode", "after") == "under":
                row["demo_start_s"] = LEAD_IN
                need = max(need, LEAD_IN + d["seconds"] + tail)
            else:
                row["demo_start_s"] = round(LEAD_IN + end + DEMO_GAP, 3)
                need = row["demo_start_s"] + d["seconds"] + tail
            row["demo_s"] = d["seconds"]
            row["demo_mode"] = d.get("mode", "after")
        slot = max(float(seg.get("min_s", 0.0)), need)
        row["fit_s"] = math.ceil(slot * 20) / 20                 # 50 ms grid
        out.append(row)
        t += row["fit_s"]
    return {"segments": out, "total_s": round(t, 3), "lead_in_s": LEAD_IN}


def _secs(p: Path) -> float:
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def true_peak_of(ffmpeg: str, media: Path) -> float:
    """True peak (dBTP) of a file's audio as ebur128 measures it, the same number QA checks."""
    err = _run([ffmpeg, "-hide_banner", "-nostats", "-i", str(media), "-af", "ebur128=peak=true", "-f", "null", "-"])
    found = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", err)
    return float(found[-1]) if found and found[-1] != "-inf" else -70.0


def limiter_chain(ceiling_db: float) -> str:
    """Peak limiter run at 4x the sample rate, so it also catches most peaks between samples (true peak)."""
    return (f"aresample=192000,alimiter=limit={10 ** (ceiling_db / 20):.4f}:attack=2:release=60:level=false,"
            "aresample=48000")


def loudness(ffmpeg: str, wav: Path) -> float:
    err = _run([ffmpeg, "-hide_banner", "-nostats", "-i", str(wav), "-af", "apad=pad_dur=0.5,ebur128", "-f", "null", "-"])
    found = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    return float(found[-1]) if found else -70.0


def mix(ffmpeg: str, video: Path, voice_dir: Path, timing: dict, out: Path,
        lufs: float = -14.0, true_peak: float = -1.5, log=print, demo_dir: Path | None = None,
        music: Path | None = None, music_rel_db: float = -20.0, sfx: list | None = None,
        stems_dir: Path | None = None, cfg: dict | None = None) -> dict:
    """Narration + audio demos + music bed + one-shot effects, finished to `lufs` with a true-peak limiter.
    Demos (demo_dir/<id>.wav) sit 1 dB under the narration (12 dB when beneath it). The music bed sits
    `music_rel_db` under the narration, ducks further while someone speaks (sidechain), and fades out
    around every demo so the viewer hears the demo alone. sfx: [{"path", "at_s", "rel_db"}]."""
    segs = timing["segments"]
    total = timing["total_s"]
    inputs, filters, labels = ["-i", str(video)], [], []
    for i, seg in enumerate(segs, start=1):
        wav = voice_dir / f"{seg['id']}.wav"
        d = min(_secs(wav), seg["speech_s"] + TAIL)
        if d > seg["fit_s"] - LEAD_IN + 1e-3:
            raise RuntimeError(f"{seg['id']}: line {d:.2f}s longer than its slot {seg['fit_s'] - LEAD_IN:.2f}s")
        start_ms = int((seg["start_s"] + LEAD_IN) * 1000)
        inputs += ["-i", str(wav)]
        filters.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=mono,atrim=0:{d:.3f},"
                       f"afade=t=out:st={max(d - 0.08, 0):.3f}:d=0.08,adelay={start_ms}:all=1[a{i}]")
        labels.append(f"[a{i}]")
    n = len(labels)
    pre = [f"{''.join(labels)}amix=inputs={n}:normalize=0,aformat=channel_layouts=stereo[vmix]"]
    bus = ["[vmix]"]
    demos = [s for s in segs if "demo_start_s" in s and demo_dir and (demo_dir / f"{s['id']}.wav").exists()]
    v_lufs = None
    if demos or music or sfx:                              # narration loudness, measured once per line
        v_lufs = sum(loudness(ffmpeg, voice_dir / f"{s['id']}.wav") for s in segs) / len(segs)

    def add_input(path: Path) -> int:
        idx = len(inputs) // 2
        inputs.extend(["-i", str(path)])
        return idx

    keep = set(absolute_demos(demo_dir, [s["id"] for s in demos])) if demos else set()
    shared = None
    if keep:                                               # level demos: one gain for all, loudest matches the voice
        shared = v_lufs - 1.0 - max(loudness(ffmpeg, demo_dir / f"{i}.wav") for i in keep)
    for s in demos:                                        # demos: level-matched to the voice
        wav = demo_dir / f"{s['id']}.wav"
        rel = -12.0 if s.get("demo_mode") == "under" else -1.0
        g = shared + (rel + 1.0) if s["id"] in keep else v_lufs + rel - loudness(ffmpeg, wav)
        idx = add_input(wav)
        start_ms = int((s["start_s"] + s["demo_start_s"]) * 1000)
        filters.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g:.2f}dB,"
                       f"adelay={start_ms}:all=1[d{idx}]")
        bus.append(f"[d{idx}]")
    for k, fx in enumerate(sfx or []):                     # one-shot effects at given times
        idx = add_input(Path(fx["path"]))
        g = v_lufs + float(fx.get("rel_db", -10.0)) - loudness(ffmpeg, Path(fx["path"]))
        filters.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g:.2f}dB,"
                       f"adelay={int(float(fx['at_s']) * 1000)}:all=1[x{idx}]")
        bus.append(f"[x{idx}]")
    if music:                                              # bed: under the voice, ducked, silent for demos
        idx = add_input(music)
        g = v_lufs + float(music_rel_db) - loudness(ffmpeg, music)
        holes = [(s["start_s"] + s["demo_start_s"], s["start_s"] + s["demo_start_s"] + s["demo_s"]) for s in demos]
        gate = "*".join(f"min(1,max(0,(abs(t-{(a0 + a1) / 2:.3f})-{(a1 - a0) / 2 + 0.15:.3f})/0.35))"
                        for a0, a1 in holes) or "1"
        filters.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total},"
                       f"volume={g:.2f}dB,volume='{gate}':eval=frame[mus]")
        pre[0] = pre[0].replace("[vmix]", "[vpre]")
        pre += ["[vpre]asplit=2[vmix][vkey]",
                "[mus][vkey]sidechaincompress=threshold=0.015:ratio=6:attack=20:release=400:knee=4[mduck]"]
        bus.append("[mduck]")
    amix = ";".join(pre) + f";{''.join(bus)}amix=inputs={len(bus)}:normalize=0,apad,atrim=0:{total}"
    limiter = limiter_chain(true_peak)

    def measure(chain: str) -> float:
        # the whole programme (voice + demos) is measured; the video input is simply not used
        err = _run([ffmpeg, "-hide_banner", "-nostats", *inputs, "-filter_complex",
                    ";".join(filters + [f"{amix}{chain},ebur128=peak=true[m]"]),
                    "-map", "[m]", "-f", "null", "-"])
        found = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
        if not found:
            raise RuntimeError("loudness measurement failed:\n" + err[-800:])
        return float(found[-1])

    gain = lufs - measure("")
    got = None
    for _ in range(4):
        got = measure(f",volume={gain:.2f}dB,{limiter}")
        if abs(got - lufs) <= 0.3:
            break
        gain += lufs - got
    stems = _stems(ffmpeg, inputs, filters, pre, bus, total, gain, stems_dir) if stems_dir else {}
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.stem + ".part.mp4")
    ceiling = true_peak
    for attempt in range(3):
        # AAC can push a sudden onset (a demo starting after a gap) past the limiter: the compressor lesson came
        # out at +0.1 dBTP (2026-12-15). Measure the encoded file and lower the ceiling by the overshoot.
        chain = filters + [f"{amix},volume={gain:.2f}dB,{limiter_chain(ceiling)}[aout]"]
        cmd = [ffmpeg, "-y", "-v", "error", *inputs, "-filter_complex", ";".join(chain),
               "-map", "0:v", "-map", "[aout]", *encode.video_args(cfg, ffmpeg, log, x264_preset="veryfast"),
               "-c:a", "aac", "-b:a", "192k", "-ac", "2",
               "-movflags", "+faststart", "-t", f"{total}", str(tmp)]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            raise RuntimeError("ffmpeg mux failed:\n" + r.stderr[-1500:])
        over = true_peak_of(ffmpeg, tmp) - true_peak
        if over <= 0 or attempt == 2:
            break
        ceiling -= over + 0.2
        log(f"mix: encoded true peak {over:+.1f} dB over {true_peak} dBTP; limiting at {ceiling:.1f} and encoding again")
    tmp.replace(out)
    log(f"mix: gain {gain:+.1f} dB -> {got:.1f} LUFS, {total:.1f}s" + (f", stems: {', '.join(stems)}" if stems else ""))
    return {"lufs": got, "gain_db": round(gain, 2), "seconds": total, "stems": stems}


def _stems(ffmpeg: str, inputs: list, filters: list, pre: list, bus: list, total: float, gain: float,
           stems_dir: Path) -> dict:
    """The same mix split by kind (voice, demos, sfx, music), each at the master's gain and before the limiter,
    so the stems summed equal the master up to the limiter. For editing in FilmCraft or any DAW."""
    groups = {"voice": [b for b in bus if b in ("[vmix]",)], "demos": [b for b in bus if b.startswith("[d")],
              "sfx": [b for b in bus if b.startswith("[x")], "music": [b for b in bus if b == "[mduck]"]}
    graph, maps, out = list(filters) + list(pre), [], {}
    stems_dir.mkdir(parents=True, exist_ok=True)
    for name, labels in groups.items():
        if not labels:
            continue
        head = f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0" if len(labels) > 1 else f"{labels[0]}anull"
        graph.append(f"{head},apad,atrim=0:{total},volume={gain:.2f}dB,aresample=48000[s_{name}]")
        f = stems_dir / f"{name}.wav"
        maps += ["-map", f"[s_{name}]", "-c:a", "pcm_s24le", "-ac", "2", str(f)]
        out[name] = f.name
    r = subprocess.run([ffmpeg, "-y", "-v", "error", *inputs, "-filter_complex", ";".join(graph), *maps],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError("stems failed:\n" + r.stderr[-1200:])
    return out


def probe_seconds(ffmpeg: str, media: Path) -> float:
    err = _run([ffmpeg, "-hide_banner", "-i", str(media)])
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    if not m:
        raise RuntimeError(f"cannot read duration of {media}")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def tighten(ffmpeg: str, src: Path, dst: Path, max_pause: float = 0.3, tempo: float = 1.0) -> None:
    """Shorten pauses inside a line to `max_pause` and speed it up by `tempo` (pitch kept)."""
    chain = [f"silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05:"
             f"stop_periods=-1:stop_duration={max_pause:.2f}:stop_threshold=-40dB:stop_silence={max_pause:.2f}"]
    if abs(tempo - 1.0) > 0.005:
        chain.append(f"atempo={tempo:.4f}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(src), "-af", ",".join(chain), str(dst)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg pace failed on {src.name}: {r.stderr[-400:]}")
