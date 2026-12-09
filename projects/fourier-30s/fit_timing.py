"""Fit each segment's length to its recorded line, so picture and voice share one clock.

    python fit_timing.py --lang en      # reads voice/sNN.wav,    updates script.json
    python fit_timing.py --lang es      # reads voice/es/sNN.wav, updates script.es.json

Per segment it writes:
  speech_s  where the speech in the WAV ends (trailing silence ignored)
  fit_s     LEAD_IN + speech_s + GAP, never shorter than the beat's animation (MIN_S)
  duration_s  ceil(fit_s) — kept for the schema, which wants whole seconds
scene.py and mux.py use fit_s when present.
"""
import argparse
import json
import math
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEAD_IN = 0.15                     # silence before each line (mux.py uses the same)
GAP = 0.35                         # breath after each line before the next beat
END_HOLD = 0.9                     # let the last picture sit after the last word
MIN_S = {"s01": 4.4, "s02": 5.7, "s03": 4.5, "s04": 3.3}   # animation time per beat in scene.py


def speech_end(ffmpeg, wav):
    err = subprocess.run([ffmpeg, "-hide_banner", "-nostats", "-i", str(wav), "-af",
                          "silencedetect=noise=-40dB:d=0.2", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    h, m, sec = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err).groups()
    total = int(h) * 3600 + int(m) * 60 + float(sec)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    # a trailing silence has a start but its end is the file end (or missing)
    if starts and (len(ends) < len(starts) or abs(ends[-1] - total) < 0.05):
        return starts[-1], total
    return total, total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="en")
    ap.add_argument("--ffmpeg", default=shutil.which("ffmpeg") or "ffmpeg")
    a = ap.parse_args()
    sf = HERE / ("script.json" if a.lang == "en" else f"script.{a.lang}.json")
    vd = HERE / ("voice" if a.lang == "en" else f"voice/{a.lang}")
    script = json.loads(sf.read_text(encoding="utf-8"))
    total = 0.0
    segs = script["segments"]
    for i, seg in enumerate(segs):
        end, length = speech_end(a.ffmpeg, vd / f"{seg['id']}.wav")
        tail = END_HOLD if i == len(segs) - 1 else GAP
        fit = max(MIN_S.get(seg["id"], 0.0), LEAD_IN + end + tail)
        fit = math.ceil(fit * 20) / 20                          # 50 ms grid
        seg.update(speech_s=round(end, 2), fit_s=fit, duration_s=math.ceil(fit))
        total += fit
        print(f"{seg['id']}: speech {end:5.2f}s (file {length:5.2f}s) -> slot {fit:5.2f}s")
    print(f"total {total:.2f}s")
    sf.write_text(json.dumps(script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
