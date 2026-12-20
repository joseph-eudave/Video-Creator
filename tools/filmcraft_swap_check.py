"""Check the scene-by-scene FilmCraft project and the clip swap against the real filmcraft-cli (owner PC only).

    tools\\.venv\\Scripts\\python.exe tools\\filmcraft_swap_check.py <repo> <empty work folder>

Builds a 3-scene project, adds an owner marker through FilmCraft, redoes s02 1 s longer, swaps it in, and
renders frames to check the picture. Prints what moved. Not a pytest test: it needs FilmCraft installed."""
import json, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1] + "/pipeline")
from engines import filmcraft
from core import editor
FF = "ffmpeg"
EXE = r"C:\Program Files\ArtCraft\FilmCraft\filmcraft-cli.exe"
b = Path(sys.argv[2]); shutil.rmtree(b, ignore_errors=True); (b / "clips").mkdir(parents=True); (b / "stems").mkdir()
def clip(sid, secs, color):
    subprocess.run([FF, "-v", "error", "-y", "-f", "lavfi", "-i", f"color={color}:s=540x960:r=30:d={secs}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(b / "clips" / f"{sid}.mp4")], check=True)
def stem(name, secs, f):
    subprocess.run([FF, "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency={f}:duration={secs}",
                    "-ar", "48000", str(b / "stems" / f"{name}.wav")], check=True)
for sid, s, c in [("s01", 2, "red"), ("s02", 3, "green"), ("s03", 2, "blue")]: clip(sid, s, c)
for n, f in [("voice", 220), ("music", 330)]: stem(n, 7, f)
def tl(d2):
    segs = [("s01", 0, 2), ("s02", 2, d2), ("s03", 2 + d2, 2)]
    return {"name": "fc-test", "width": 540, "height": 960, "fps": 30, "duration_s": 4 + d2, "language": "en",
            "video": [{"track": "V1", "path": f"clips/{s}.mp4", "at_s": a, "dur_s": d, "segment": s} for s, a, d in segs],
            "stems": {"voice": "stems/voice.wav", "music": "stems/music.wav"},
            "markers": [{"at_s": a, "label": s} for s, a, _ in segs]}
(b / "timeline.json").write_text(json.dumps(tl(3)))
cfg = {"engines": {"editor": {"filmcraft": {"cli": EXE}}}}
r1 = filmcraft.build(cfg, b, log=print)
proj = b / "edit" / "lesson.fcproj"
def seq():
    out = subprocess.run([EXE, "--project", str(proj), "inspect", "sequence"], capture_output=True, text=True, encoding="utf-8")
    return out
print("BUILD", r1["ok"], r1["status"])
# A real hand edit through FilmCraft: a marker the owner adds at 6.5 s (after s02), saved by FilmCraft itself
data = json.loads(proj.read_text(encoding="utf-8"))
print("scene clips", {k: len(v) for k, v in editor.scene_clips(data).items()})
print("hand edit:", subprocess.run([EXE, "--project", str(proj), "--save", "exec", "playhead.set", "seconds=6.5"], capture_output=True, text=True).returncode,
      subprocess.run([EXE, "--project", str(proj), "--save", "exec", "markers.add", "target=program", "name=OWNER"], capture_output=True, text=True).returncode)
print("edited?", filmcraft.edited(proj))
before = {k: [(c["start"], c["duration"]) for c in v] for k, v in editor.scene_clips(json.loads(proj.read_text(encoding="utf-8"))).items()}
# Redo s02: now 4 s and yellow
clip("s02", 4, "yellow"); (b / "timeline.json").write_text(json.dumps(tl(4)))
r2 = filmcraft.build(cfg, b, log=print)
print("SWAP", r2["ok"], r2["status"], r2.get("swapped"))
after_data = json.loads(proj.read_text(encoding="utf-8"))
after = {k: [(c["start"], c["duration"]) for c in v] for k, v in editor.scene_clips(after_data).items()}
print("before", before); print("after ", after)
s = seq(); print("inspect exit", s.returncode, s.stderr[-300:])
Path(b / "inspect-after.json").write_text(s.stdout, encoding="utf-8")
for t, want in [(1.0, "red"), (3.0, "green?->yellow"), (5.5, "yellow"), (6.5, "blue")]:
    png = b / f"f{t}.png"
    r = subprocess.run([EXE, "--project", str(proj), "render", "--seconds", str(t), "--out", str(png)], capture_output=True, text=True)
    px = subprocess.run([FF, "-v", "error", "-i", str(png), "-vf", "scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    print("frame", t, r.returncode, tuple(px[:3]), want, r.stderr[-200:])
print("OWNER marker kept:", "OWNER" in proj.read_text(encoding="utf-8"))
print("kept copy:", r2.get("kept_copy"))
