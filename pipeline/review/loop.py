"""One review round from start to finish: make the pictures, run the checks, write TASK.md for the reviewer.

    vc review prepare <video.mp4> [--visuals-log logs/visuals.log] [--out dir]
    vc review score <review dir> <scores.json> [--reviewer name]

(or `python -m review.loop ...` from the pipeline folder).
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import autocheck, rubric, sheets


def find_ffmpeg() -> str:
    try:
        from core import config
        return config.ffmpeg(config.load())
    except Exception:                                                     # noqa: BLE001
        return shutil.which("ffmpeg") or "ffmpeg"


def review_dir_for(video: Path) -> Path:
    return Path(video).parent / "review"


def prepare(ffmpeg: str, video: Path, out: Path | None = None, visuals_log: Path | None = None,
            opts: dict | None = None) -> dict:
    """Round folder with contact.png, phone.png, strip-NN.png, auto.json and TASK.md. Returns a summary."""
    o = opts or {}
    video = Path(video)
    base = Path(out) if out else review_dir_for(video)
    rec = rubric.load(base / "review.json")
    rdir = base / f"round-{len(rec['rounds']) + 1:02d}"
    rdir.mkdir(parents=True, exist_ok=True)
    files = []
    sheets.first_frame(ffmpeg, video, rdir / "frame0.png")
    files.append("frame0.png (frame 0, the picture a viewer sees before any sound: judge it with the sound off)")
    sheets.contact_sheet(ffmpeg, video, rdir / "contact.png", n=int(o.get("contact_frames", 24)))
    files.append("contact.png (whole video; tile times in contact.json)")
    sheets.phone_sheet(ffmpeg, video, rdir / "phone.png")
    files.append("phone.png (phone feed size: every word must be readable here)")
    auto = autocheck.run(ffmpeg, video, visuals_log, float(o.get("max_still_s", 6.0)), float(o.get("hook_s", 3.0)),
                         float(o.get("flicker_jump", 10.0)),
                         float(o.get("first_frame_min_content", autocheck.FIRST_FRAME_MIN)))
    moments = sorted({*[i["at_s"] for i in auto["issues"] if i["check"] == "flicker" and i["at_s"] is not None],
                      *sheets.action_times(ffmpeg, video, int(o.get("strips", 3)))})[:5]
    for k, t in enumerate(moments, 1):
        sheets.action_strip(ffmpeg, video, t, rdir / f"strip-{k:02d}.png")
        files.append(f"strip-{k:02d}.png (8 frames 0.1 s apart around {t:.1f} s)")
    (rdir / "auto.json").write_text(json.dumps(auto, indent=1), encoding="utf-8")
    (rdir / "TASK.md").write_text(rubric.task_text(files, auto), encoding="utf-8")
    return {"round_dir": str(rdir), "pictures": files, "auto_ok": auto["ok"], "issues": len(auto["issues"])}


def score(review_dir: Path, scores: dict, reviewer: str = "", max_rounds: int = rubric.MAX_ROUNDS) -> dict:
    review_dir = Path(review_dir)
    rounds = sorted(review_dir.glob("round-*"))
    auto = json.loads((rounds[-1] / "auto.json").read_text(encoding="utf-8")) if rounds and \
        (rounds[-1] / "auto.json").exists() else {}
    return rubric.record_round(review_dir / "review.json", scores, auto, reviewer, max_rounds)


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="review")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("video")
    p.add_argument("--out")
    p.add_argument("--visuals-log")
    s = sub.add_parser("score")
    s.add_argument("review_dir")
    s.add_argument("scores")
    s.add_argument("--reviewer", default="")
    a = ap.parse_args(argv)
    if a.cmd == "prepare":
        res = prepare(find_ffmpeg(), Path(a.video), Path(a.out) if a.out else None,
                      Path(a.visuals_log) if a.visuals_log else None)
    else:
        res = score(Path(a.review_dir), json.loads(Path(a.scores).read_text(encoding="utf-8")), a.reviewer)
    print(json.dumps(res, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
