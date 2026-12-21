"""Lay each voice/sNN.wav at the start of its segment, normalise, and mux with the Manim render.

    python mux.py --lang en            # video media/videos/scene/1920p30/Fourier_en.mp4, voice/sNN.wav
    python mux.py --lang es            # video .../Fourier_es.mp4, voice/es/sNN.wav, script.es.json

Needs only Python 3 + FFmpeg. Output: out/fourier-30s-<lang>.mp4 (H.264 + AAC, -14 LUFS, Shorts-ready).
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEAD_IN = 0.15  # seconds of silence before each line starts
TARGET_LUFS = -14.0  # YouTube/Shorts playback reference


def secs(p):
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="en")
    ap.add_argument("--video")
    ap.add_argument("--voice-dir")
    ap.add_argument("--ffmpeg", default=shutil.which("ffmpeg") or "ffmpeg")
    ap.add_argument("--out")
    a = ap.parse_args()
    global SCRIPT
    SCRIPT = json.loads((HERE / ("script.json" if a.lang == "en" else f"script.{a.lang}.json")).read_text(encoding="utf-8"))
    a.video = a.video or str(HERE / f"media/videos/scene/1920p30/Fourier_{a.lang}.mp4")
    a.voice_dir = a.voice_dir or str(HERE / ("voice" if a.lang == "en" else f"voice/{a.lang}"))
    a.out = a.out or str(HERE / f"out/fourier-30s-{a.lang}.mp4")

    vd, video = Path(a.voice_dir), Path(a.video)
    if not video.exists():
        sys.exit(f"missing render: {video} (run: VC_LANG={a.lang} manim -qh --fps 30 scene.py Fourier -o Fourier_{a.lang})")

    inputs, filters, labels, t, problems = ["-i", str(video)], [], [], 0.0, []
    for i, seg in enumerate(SCRIPT["segments"], start=1):
        wav = vd / f"{seg['id']}.wav"
        if not wav.exists():
            sys.exit(f"missing {wav} (run voice/fish_voice.py)")
        d = secs(wav)
        slot = seg.get("fit_s", seg["duration_s"])
        d = min(d, seg.get("speech_s", d) + 0.12)  # drop trailing silence beyond a short tail
        room = slot - LEAD_IN
        if d > room:
            problems.append(f"{seg['id']}: line is {d:.2f}s but the slot leaves {room:.2f}s")
        start_ms = int((t + LEAD_IN) * 1000)
        inputs += ["-i", str(wav)]
        filters.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=mono,atrim=0:{d:.3f},"
                       f"afade=t=out:st={max(d - 0.08, 0):.3f}:d=0.08,adelay={start_ms}:all=1[a{i}]")
        labels.append(f"[a{i}]")
        print(f"{seg['id']}: starts {t + LEAD_IN:5.2f}s, {d:4.2f}s long, slot {slot}s")
        t += slot

    if problems:
        print("\nOVERLAP — lines would run into the next segment:\n  " + "\n  ".join(problems))
        print("Fix: python fit_timing.py --lang <lang>, then re-render the scene.")
        sys.exit(2)

    n = len(labels)
    mix = f"{''.join(labels)}amix=inputs={n}:normalize=0,apad,atrim=0:{t}"
    # pass 1: measure integrated loudness (EBU R128) of the voice-only mix
    audio_only = [f.replace(f"[{i}:a]", f"[{i - 1}:a]") for i, f in enumerate(filters, start=1)]
    audio_only = [re.sub(r"\[a(\d+)\]", r"[b\1]", f) for f in audio_only]
    mix_b = re.sub(r"\[a(\d+)\]", r"[b\1]", mix)
    limiter = f"alimiter=limit={10 ** (-1.5 / 20):.4f}:attack=2:release=60:level=false"

    def measure(chain):
        err = subprocess.run([a.ffmpeg, "-hide_banner", "-nostats", *inputs[2:], "-filter_complex",
                              ";".join(audio_only + [f"{mix_b}{chain},ebur128=peak=true[m]"]),
                              "-map", "[m]", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
        return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", err)[-1])

    # fixed gain + limiter at -1.5 dBFS; the limiter eats some loudness on peaky reads,
    # so re-measure after it and correct (converges in 2-3 passes)
    gain = TARGET_LUFS - measure("")
    for _ in range(3):
        got = measure(f",volume={gain:.2f}dB,{limiter}")
        if abs(got - TARGET_LUFS) <= 0.3:
            break
        gain += TARGET_LUFS - got
    filters.append(f"{mix},volume={gain:.2f}dB,{limiter},aresample=48000[aout]")
    print(f"loudness: gain {gain:+.1f} dB -> {got:.1f} LUFS (target {TARGET_LUFS})")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    cmd = [a.ffmpeg, "-y", "-v", "error", *inputs, "-filter_complex", ";".join(filters),
           "-map", "0:v", "-map", "[aout]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ac", "2",
           "-movflags", "+faststart", "-t", f"{t}", a.out]
    subprocess.run(cmd, check=True)
    print(f"\nwrote {a.out} ({t:.1f}s)")
    to_output(Path(a.out))


def to_output(video):
    """Every final video also lands in the project's output/<name>/ folder (pipeline/core/outbox.py)."""
    try:
        sys.path.insert(0, str(HERE.parents[1] / "pipeline"))
        from core import config, outbox
        f = outbox.place_file(config.load(), HERE, video, source="projects/fourier-30s/mux.py",
                              note="legacy vp project render")
        if f:
            print(f"output: {f}")
    except Exception as e:  # noqa: BLE001 - the video is written; output/ is a copy
        print(f"output: could not copy to the output folder ({e}); run: vc output <topic> --file {video}")


if __name__ == "__main__":
    main()
