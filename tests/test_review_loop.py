"""Scored review loop (pipeline/review): sheets, automatic checks, rubric rounds, MCP tools."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from review import autocheck, loop, rubric, sheets

FFMPEG = shutil.which("ffmpeg")


def card(**low):
    c = {k: {"score": 9, "why": ""} for k in rubric.IDS}
    for k, v in low.items():
        c[k] = {"score": v, "why": f"{k} problem at tile 3"}
    return c


def test_spread_times_cover_the_hook_and_the_end():
    t = sheets.spread_times(60.0, 24)
    assert len(t) == 24 and t[0] <= 0.2 and t[-1] >= 59.7
    assert t == sorted(t)
    assert sheets.spread_times(1.0, 1) == [0.2]
    assert sheets.grid_for(24, 6) == (6, 4) and sheets.grid_for(5, 6) == (5, 1)


def test_strip_stays_inside_the_video():
    assert sheets.strip_times(0.1, 10.0) == [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]
    assert sheets.strip_times(9.95, 10.0)[-1] <= 10.0


def test_peaks_are_the_biggest_changes_kept_apart():
    scores = [(0.5, 0.02), (1.0, 0.9), (1.5, 0.8), (5.0, 0.5), (9.0, 0.3), (9.5, 0.05)]
    assert sheets.pick_peaks(scores, k=3, min_gap_s=2.0) == [1.0, 5.0, 9.0]
    text = "frame:0 pts:0 pts_time:1.0\nlavfi.scene_score=0.9\nframe:1 pts:1 pts_time:2.0\nlavfi.scene_score=0.1\n"
    assert sheets.parse_scene_scores(text) == [(1.0, 0.9), (2.0, 0.1)]


def test_flicker_is_an_up_and_down_jump_not_a_fade():
    fade = [(i / 30, 10 + i * 12) for i in range(10)]                    # steady rise: a fade
    assert autocheck.flicker_events(fade) == []
    flick = [(0.0, 50), (0.033, 50), (0.067, 200), (0.1, 50), (0.133, 50)]
    ev = autocheck.flicker_events(flick)
    assert ev == [{"at_s": 0.067, "until_s": 0.067, "frames": 1}]


def test_issues_name_the_second_and_what_to_do():
    iss = autocheck.issues_from([], [(0.0, 3.5), (10.0, 18.0)], [(20.0, 21.0)], 30.0,
                                ["[lesson_scene] s03 layout: label outside the frame"])
    kinds = {(i["check"], i["severity"]) for i in iss}
    assert ("hook", "error") in kinds and ("still", "warning") in kinds and ("black", "error") in kinds
    lay = [i for i in iss if i["check"] == "layout"][0]
    assert lay["segment"] == "s03" and lay["fix"]
    short = autocheck.issues_from([], [(12.0, 15.0)], [], 30.0, [])          # 3 s still: fine
    assert short == []


def test_layout_issues_read_the_scene_log(tmp_path):
    log = tmp_path / "visuals.log"
    log.write_text("[lesson_scene] s02 layout: text overlaps the wave\n[other] layout x\n[lesson_scene] ok\n")
    assert autocheck.layout_issues(log) == ["s02 layout: text overlaps the wave"]
    assert autocheck.layout_issues(tmp_path / "missing.log") == []


def test_score_card_needs_every_criterion_and_reasons_for_low_scores():
    assert rubric.validate(card()) == []
    bad = card()
    bad["hook"] = {"score": 6, "why": ""}
    bad["motion"] = {"score": 11}
    del bad["variety"]
    bad["vibes"] = 5
    errs = " | ".join(rubric.validate(bad))
    assert "hook: a score under 8 needs a reason" in errs and "motion: score must be" in errs
    assert "variety: missing" in errs and "vibes: not a criterion" in errs


def test_fix_list_is_the_three_lowest():
    fx = rubric.fix_list(card(hook=5, readability=7, variety=4, motion=6))
    assert [f["criterion"] for f in fx] == ["variety", "hook", "motion"]
    assert fx[0]["an_eight_looks_like"]


def test_rounds_pass_fix_or_stop(tmp_path):
    rec = tmp_path / "review.json"
    r1 = rubric.record_round(rec, card(hook=5), {"issues": []})
    assert not r1["passed"] and r1["next"].startswith("fix")
    r2 = rubric.record_round(rec, card(), {"issues": [{"severity": "error", "check": "flicker"}]})
    assert not r2["passed"]                                              # automatic errors block a pass
    r3 = rubric.record_round(rec, card(variety=6), {"issues": []})
    assert r3["next"].startswith("stop") and r3["round"] == 3
    ok = rubric.record_round(tmp_path / "other.json", card(), {"issues": [{"severity": "warning"}]})
    assert ok["passed"] and ok["next"].startswith("done")
    assert json.loads(rec.read_text())["rounds"][0]["fix_list"][0]["criterion"] == "hook"
    with pytest.raises(ValueError):
        rubric.record_round(rec, {"hook": 3})


def test_task_text_lists_pictures_checks_and_the_answer_format():
    t = rubric.task_text(["contact.png"], {"issues": [{"severity": "error", "check": "flicker", "at_s": 4.8,
                                                        "what": "brightness jumps"}]})
    assert "contact.png" in t and "flicker at 4.8 s" in t
    js = t.split("```json")[1].split("```")[0]
    assert set(json.loads(js)) == set(rubric.IDS)


@pytest.mark.skipif(not FFMPEG, reason="needs ffmpeg")
def test_a_round_on_a_real_video_finds_the_flicker(tmp_path):
    v = tmp_path / "v.mp4"
    subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=180x320:d=4:r=25", "-vf",
                    "geq=lum='if(eq(N,50),255,lum(X,Y))':cb='cb(X,Y)':cr='cr(X,Y)'", "-pix_fmt", "yuv420p", str(v)],
                   check=True)
    res = loop.prepare(FFMPEG, v)
    rd = Path(res["round_dir"])
    assert rd.name == "round-01" and (rd / "contact.png").exists() and (rd / "phone.png").exists()
    meta = json.loads((rd / "contact.json").read_text())
    assert len(meta["tiles"]) == 24 and meta["tiles"][0]["t"] <= 0.2
    auto = json.loads((rd / "auto.json").read_text())
    fl = [i for i in auto["issues"] if i["check"] == "flicker"]
    assert fl and abs(fl[0]["at_s"] - 2.0) < 0.1
    assert any("strip" in p and "2.0 s" in p for p in res["pictures"])   # a strip around the flicker
    out = loop.score(rd.parent, card())
    assert not out["passed"]                                             # the flicker is an automatic error
    assert loop.prepare(FFMPEG, v)["round_dir"].endswith("round-02")


def test_mcp_tools_stay_inside_the_repo_and_serve_every_card(tmp_path):
    pytest.importorskip("mcp.server.mcpserver")
    from review import mcp_server as m
    for step in m.STEPS:
        assert len(m.get_step_card(step)) > 200 and len(m.get_guide(step)) > 200
    with pytest.raises(ValueError):
        m._safe(str(tmp_path / "x.mp4"))
    with pytest.raises(ValueError):
        m.get_step_card("nope")
