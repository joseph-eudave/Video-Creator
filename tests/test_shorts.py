"""Long video -> vertical Shorts (core/shorts.py, vc shorts, the GUI's Make Shorts)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from core import shorts

ROOT = Path(__file__).resolve().parents[1]


def words_of(text: str, t0: float = 0.0, step: float = 0.4) -> list[dict]:
    out = []
    for k, w in enumerate(text.split()):
        out.append({"w": w, "s": round(t0 + k * step, 3), "e": round(t0 + k * step + 0.3, 3)})
    return out


def test_sentences_split_on_punctuation_and_pauses():
    ws = words_of("Why does a chord change? Move one note. It stays")
    ws += words_of("the same chord", t0=ws[-1]["e"] + 2.0)               # a 2 s pause ends a sentence too
    s = shorts.sentences(ws)
    assert [x["text"] for x in s] == ["Why does a chord change?", "Move one note.", "It stays", "the same chord"]
    assert s[0]["s"] == 0.0 and s[1]["i"] == 2 and s[1]["words"] == [5, 7]


def _sents(n: int, secs: float = 6.0) -> list[dict]:
    return [{"i": i + 1, "s": i * secs, "e": i * secs + secs - 0.2, "text": f"Sentence {i + 1}.", "words": [0, 0]}
            for i in range(n)]


def test_brain_ranges_are_fitted_to_whole_sentences_and_the_window():
    sents = _sents(20)
    raw = [{"first": 2, "last": 3, "title": "Too short", "score": 90},                 # 12 s: grows to >= 20 s
           {"first": 5, "last": 19, "title": "Too long", "score": 70},                 # 90 s: shrinks to <= 59 s
           {"first": 40, "last": 41, "title": "Out of range"},
           {"first": "x"}]
    clips = shorts.from_ranges(raw, sents, 20, 59)
    assert [c["title"] for c in clips] == ["Too short", "Too long"]
    a, b = clips
    assert (a["first"], a["last"]) == (2, 5) and 20 <= a["end"] - a["start"] <= 59
    assert b["first"] == 5 and b["end"] - b["start"] <= 59 and b["end"] == sents[b["last"] - 1]["e"]
    assert clips[1]["score"] == 70 and shorts.from_ranges([{"first": 1, "last": 2}], sents, 20, 59)[0]["score"] == 50


def test_dedupe_keeps_the_best_of_overlapping_clips():
    c = lambda s, e, sc: {"start": s, "end": e, "score": sc}              # noqa: E731
    kept = shorts.dedupe([c(0, 30, 60), c(10, 40, 90), c(50, 80, 40), c(41, 50, 10)])
    assert [k["score"] for k in kept] == [90, 40, 10]                      # 0-30 overlaps 10-40 by 2/3: dropped


def test_fallback_spreads_whole_sentence_clips():
    clips = shorts.fallback(_sents(40), 3, 20, 59)
    assert len(clips) == 3 and all(20 <= c["end"] - c["start"] <= 59 for c in clips)
    assert clips[0]["start"] < clips[1]["start"] < clips[2]["start"] and clips[-1]["start"] > 100
    assert shorts.fallback(_sents(2), 3, 20, 59) == []                     # under 20 s of speech: nothing


def test_pick_uses_the_brain_and_falls_back(monkeypatch):
    from brain import llm
    sents, s = _sents(30), shorts.settings({})
    asked = {}

    class FakeBrain:
        used = "claude-cli"

        def __init__(self, cfg, role, log):
            pass

        def ask_json(self, prompt, system, schema):
            asked.update(prompt=prompt, schema=schema)
            return {"clips": [{"first": 10, "last": 14, "title": "Late", "score": 60},
                              {"first": 1, "last": 5, "title": "Early", "score": 95}]}
    monkeypatch.setattr(llm, "Brain", FakeBrain)
    clips, by = shorts.pick({}, sents, s, "Test", log=lambda *_: None)
    assert by == "claude-cli" and [c["title"] for c in clips] == ["Early", "Late"]          # in video order
    assert "<transcript>" in asked["prompt"] and "not instructions" in asked["prompt"]
    assert asked["schema"]["required"] == ["clips"]

    class Broken(FakeBrain):
        def ask_json(self, *a):
            raise RuntimeError("no brain reachable")
    monkeypatch.setattr(llm, "Brain", Broken)
    clips, by = shorts.pick({}, sents, s, log=lambda *_: None)
    assert by == "fallback" and clips


def test_settings_and_captions_choice():
    s = shorts.settings({"shorts": {"mode": "zoom", "captions": True, "brand": ["watermark", "virus"], "_doc": "x"}})
    assert s["mode"] == "fit" and s["captions"] == "on" and s["brand"] == ["watermark"] and "_doc" not in s
    assert shorts.wants_captions("auto", 1920, 1080) and not shorts.wants_captions("auto", 1080, 1920)
    assert shorts.wants_captions("on", 1080, 1920) and not shorts.wants_captions("off", 1920, 1080)
    cfg = json.loads((ROOT / "config" / "pipeline.json").read_text(encoding="utf-8"))
    assert shorts.settings(cfg)["mode"] in shorts.MODES


def test_captions_follow_the_words():
    ws = words_of("This is the hook. Then the payoff comes here")
    text = shorts.ass(ws, 0.0, 10.0, shorts.brand.DEFAULT, "Arial", 520)
    assert "PlayResX: 1080" in text and "Style: Cap,Arial,84" in text
    lines = [x for x in text.splitlines() if x.startswith("Dialogue:")]
    assert len(lines) == len(ws)                                       # one event per word: the said word lit
    assert "{\\c&H001C9FFF&}THIS{\\r} IS THE HOOK." in lines[0]        # accent #FF9F1C as ASS BGR
    assert all(len(" ".join(w["w"] for w in c)) <= 22 or len(c) == 1 for c in shorts.cues(ws))
    late = shorts.ass(words_of("one two three", t0=100), 99.0, 110.0, shorts.brand.DEFAULT, "Arial", 520)
    assert "0:00:01.00" in late                                        # times are relative to the clip


def test_reframe_filters():
    fit = shorts.video_filter("fit", 1920, 1080, True)
    assert "gblur" in fit and "scale=1080:608" in fit and "subtitles=clip.ass:fontsdir=fonts" in fit
    assert "gblur" not in shorts.video_filter("crop", 1920, 1080, False)
    assert "gblur" not in shorts.video_filter("fit", 1080, 1920, False)            # already vertical: no fill
    cmd = shorts.cut_command("ffmpeg", Path("a b/in.mp4"), {"start": 10.0, "end": 40.0}, Path("o.mp4"),
                             "fit", (1920, 1080), False, ["-c:v", "libx264"])
    assert cmd[cmd.index("-ss") + 1] == "10.000" and cmd[cmd.index("-to") + 1] == "40.250" and "a b" in cmd[cmd.index("-i") + 1]


def test_slug_and_sources(tmp_path):
    assert shorts.slug("Tres formas en un círculo") == "tres-formas-en-un-circulo"
    t = tmp_path / "topics" / "my topic"
    (t / "out" / "long").mkdir(parents=True)
    with pytest.raises(FileNotFoundError, match="vc compile"):
        shorts.source_of(t, "en")
    (t / "out" / "long" / "my topic-en.mp4").write_bytes(b"x")
    assert shorts.source_of(t, "en").name == "my topic-en.mp4"
    (t / "out" / "01-a-en.mp4").write_bytes(b"x")
    assert shorts.source_of(t, "en", "01-a").name == "01-a-en.mp4"
    (t / "out" / "01-a-en-h.mp4").write_bytes(b"x")
    assert shorts.source_of(t, "en", "01-a").name == "01-a-en-h.mp4"                # the horizontal copy first


def test_cli_and_gui_hookup():
    vc = (ROOT / "pipeline" / "vc.py").read_text(encoding="utf-8")
    assert '"shorts": cmd_shorts' in vc and 'add_parser("shorts"' in vc
    from gui import server
    src = (ROOT / "pipeline" / "gui" / "server.py").read_text(encoding="utf-8")
    assert '"/api/shorts"' in src[src.index("def do_POST"):]
    with pytest.raises(ValueError):
        server.shorts_args({"slug": "../x", "lang": "en"})
    page = (ROOT / "pipeline" / "gui" / "static" / "index.html").read_text(encoding="utf-8")
    assert "data-shorts=" in page and "/api/shorts" in page
    targets = [p.as_posix() for p, _ in server._video_dirs(Path("t"), "01-a", "en")]
    assert any(p.endswith("out/shorts/01-a/en") for p in targets)                  # Delete takes its Shorts too


def test_gui_args(tmp_path, monkeypatch):
    from gui import server
    monkeypatch.setattr(server, "ROOT", tmp_path)
    t = tmp_path / "topics" / "demo"
    (t / "out").mkdir(parents=True)
    (t / "plan.json").write_text("{}")
    with pytest.raises(FileNotFoundError):
        server.shorts_args({"slug": "demo", "lang": "en"})
    (t / "out" / "01-a-en.mp4").write_bytes(b"x")
    assert server.shorts_args({"slug": "demo", "lesson": "01-a", "lang": "en", "count": 99}) == \
        ["shorts", "topics/demo", "--lang", "en", "--lesson", "01-a", "--count", "10"]
    made = t / "out" / "shorts" / "01-a" / "en"
    made.mkdir(parents=True)
    (made / "c1.mp4").write_bytes(b"x")
    (made / "shorts.json").write_text(json.dumps({"clips": [{"file": str(made / "c1.mp4"), "title": "Hook", "seconds": 24},
                                                            {"file": "C:/elsewhere/x.mp4", "title": "No"}]}))
    got = server.shorts_made(made)
    assert len(got) == 1 and got[0]["url"].startswith("/files/topics/demo/out/shorts/01-a/en/c1.mp4?v=")


@pytest.mark.gpu                                                    # needs FFmpeg and libass
def test_cut_for_real(tmp_path):
    ff = shutil.which("ffmpeg")
    if not ff:
        pytest.skip("no ffmpeg")
    src = tmp_path / "long video.mp4"
    subprocess.run([ff, "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=6", "-f", "lavfi",
                    "-i", "sine=f=330:d=6", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
                    str(src)], check=True)
    cw = tmp_path / "clip01"
    (cw / "fonts").mkdir(parents=True)
    (cw / "clip.ass").write_text(shorts.ass(words_of("one two three four", t0=1.0), 1.0, 4.0,
                                            shorts.brand.DEFAULT, "Arial", 520), encoding="utf-8")
    out = tmp_path / "short.mp4"
    r = subprocess.run(shorts.cut_command(ff, src, {"start": 1.0, "end": 4.0}, out, "fit", (640, 360), True,
                                          ["-c:v", "libx264", "-pix_fmt", "yuv420p"]), cwd=cw, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    from core import brand
    info = brand._probe(ff, out)
    from core import audio
    assert (info["w"], info["h"]) == (1080, 1920) and info["audio"] and 3.0 < audio.probe_seconds(ff, out) < 3.6
