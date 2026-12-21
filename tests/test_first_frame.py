"""Sound-off first frame (research 2026-12-20, suggestion 3): cold open at frame 0, the frame-0 review check, and
one spoken-hook limit."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from brain import guidelines, prompts, schemas
from core import build, config
from review import autocheck, loop, rubric

ROOT = Path(__file__).resolve().parents[1]
FFMPEG = shutil.which("ffmpeg")


def test_one_spoken_hook_limit_in_config_and_guidelines():
    cfg = json.loads((ROOT / "config" / "pipeline.json").read_text(encoding="utf-8-sig"))
    rules = guidelines.load(ROOT / "config" / "scripting-guidelines.md")
    assert float(cfg["hooks"]["max_hook_s"]) == float(rules["hook_max_s"]) == 3.0


def test_content_share_tells_an_empty_stage_from_a_picture():
    assert autocheck.content_share(b"") == 0.0
    assert autocheck.content_share(bytes([22]) * 1000) == 0.0
    title_only = bytes([22]) * 976 + bytes([180]) * 24                  # 2.4 %: navy stage, title, caption line
    assert autocheck.content_share(title_only) == pytest.approx(0.024)
    picture = bytes([22]) * 800 + bytes(range(100, 200)) * 2           # 20 % drawn
    assert autocheck.content_share(picture) == pytest.approx(0.2)


def test_nearly_empty_first_frame_is_an_error_with_a_fix():
    iss = autocheck.issues_from([], [], [], 30.0, [], first_frame=0.024)
    ff = [i for i in iss if i["check"] == "first_frame"]
    assert ff and ff[0]["severity"] == "error" and ff[0]["at_s"] == 0.0
    assert "cold_open" in ff[0]["fix"]
    assert not [i for i in autocheck.issues_from([], [], [], 30.0, [], first_frame=0.09) if i["check"] == "first_frame"]
    assert not [i for i in autocheck.issues_from([], [], [], 30.0, []) if i["check"] == "first_frame"]
    stricter = autocheck.issues_from([], [], [], 30.0, [], first_frame=0.09, first_frame_min=0.1)
    assert [i for i in stricter if i["check"] == "first_frame"]


def test_rubric_asks_the_sound_off_question_on_frame0():
    assert "first_frame" in rubric.IDS
    crit = rubric.CRITERIA[rubric.IDS.index("first_frame")]
    assert "sound off" in crit["question"] and "frame0.png" in crit["look_at"]
    assert "frame0.png" in rubric.task_text(["frame0.png (frame 0)"], {"issues": []})


def test_planner_names_a_cold_open_and_a_summary():
    p = prompts.plan({"topic": "filters"}, "", 3, 3, 60)
    assert '"cold_open"' in p and '"summary"' in p
    assert {"cold_open", "summary"} <= set(schemas.PLAN["properties"]["lessons"]["items"]["properties"])
    w = prompts.write_en({"id": "01-x", "cold_open": "a filter knob sweeping"}, "", 150, 2.7, "", {})
    assert "COLD OPEN" in w and "frame 0" in w


def test_visuals_stage_turns_the_cold_open_on_and_keys_the_clips(tmp_path):
    class Ctx:
        cfg = config.load()
    on, off = Ctx(), Ctx()
    off.cfg = {**on.cfg, "hooks": {**on.cfg.get("hooks", {}), "cold_open": False}}
    assert build._cold_open(on) is True and build._cold_open(off) is False
    scene = (ROOT / "pipeline" / "visuals" / "lesson_scene.py").read_text(encoding="utf-8")
    src = (ROOT / "pipeline" / "core" / "build.py").read_text(encoding="utf-8")
    assert 'VC_COLD_OPEN' in scene and 'VC_COLD_OPEN="1" if _cold_open(ctx)' in src
    assert 'params["cold_open"] = True' in src                     # a toggle re-renders the clips


@pytest.mark.skipif(not FFMPEG, reason="needs ffmpeg")
def test_review_round_has_frame0_and_measures_it(tmp_path):
    video = tmp_path / "v.mp4"
    subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x0F1726:s=180x320:d=4:r=10",
                    "-pix_fmt", "yuv420p", str(video)], check=True)
    r = loop.prepare(FFMPEG, video, tmp_path / "review")
    rd = Path(r["round_dir"])
    assert (rd / "frame0.png").exists()
    auto = json.loads((rd / "auto.json").read_text(encoding="utf-8"))
    assert auto["first_frame_content"] == 0.0
    assert any(i["check"] == "first_frame" for i in auto["issues"])
