"""Score beats (engines/notation.py): notes and chords -> MusicXML -> MuseScore -> stage-coloured still overlay.
Everything but the engraving runs without MuseScore; one test engraves for real when MuseScore is installed."""
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from engines import notation as nt
from visuals import beats

ROOT = Path(__file__).resolve().parents[1]


def parse(beat):
    return ET.fromstring(nt.musicxml(beat).split("?>", 1)[1].split(">", 1)[1])   # drop the XML decl and DOCTYPE


def notes_of(root):
    return [(m.get("number"), n) for m in root.iter("measure") for n in m.findall("note")]


@pytest.mark.parametrize("beat, problem", [
    ({"type": "score"}, "needs notes or chords"),
    ({"type": "score", "notes": ["C4"], "chords": [["C4"]]}, "needs notes or chords"),
    ({"type": "score", "notes": ["H4"]}, "must look like"),
    ({"type": "score", "notes": ["C4"] * 17}, "at most 16"),
    ({"type": "score", "notes": ["C4", "D4"], "durations": [1]}, "durations"),
    ({"type": "score", "notes": ["C4"], "durations": [0.3]}, "durations"),
    ({"type": "score", "notes": ["C4"], "key": "H"}, "key 'H'"),
    ({"type": "score", "notes": ["C4"], "time": "5/4"}, "time '5/4'"),
    ({"type": "score", "notes": ["C4"], "clef": "alto"}, "clef 'alto'"),
    ({"type": "score", "notes": ["C4"], "names": ["dominant"]}, "names"),
    ({"type": "score", "chords": [["C4", "D4", "E4", "F4", "G4", "A4", "B4"]]}, "more than 6"),
])
def test_bad_scores_are_caught(beat, problem):
    assert any(problem in e for e in nt.check(beat)), nt.check(beat)


def test_scores_reach_the_writer_and_the_beat_checker():
    assert '"type":"score"' in beats.DSL_DOC and "SCORE_DOC_MARKER" not in beats.DSL_DOC
    assert "score" in beats.REQUIRED
    assert beats.check([{"id": "s4", "narration": "x", "visual": {"type": "score", "notes": ["C4", "E4"]}}]) == []
    errs = beats.check([{"id": "s4", "narration": "x", "visual": {"type": "score"}}])
    assert errs and errs[0].startswith("s4: score needs")


def test_quarter_notes_fill_bars_and_the_last_bar_is_padded_with_a_rest():
    root = parse({"type": "score", "notes": ["C4", "D4", "E4", "F4", "G4"]})
    ns = notes_of(root)
    assert [m for m, _ in ns] == ["1"] * 4 + ["2"] * 2
    assert ns[-1][1].find("rest") is not None and ns[-1][1].findtext("type") == "half" and ns[-1][1].find("dot") is not None
    assert root.find(".//time/beats").text == "4" and root.find(".//clef/sign").text == "G"


def test_a_note_across_the_barline_is_split_and_tied():
    root = parse({"type": "score", "notes": ["C4", "D4", "E4", "F4"], "durations": [1, 1, 1, 2]})
    f = [n for _, n in notes_of(root) if n.findtext("pitch/step") == "F"]
    assert len(f) == 2
    assert [t.get("type") for t in f[0].findall("tie")] == ["start"] and f[0].findtext("type") == "quarter"
    assert [t.get("type") for t in f[1].findall("tie")] == ["stop"] and f[1].findtext("type") == "quarter"


def test_accidentals_follow_the_key_signature_and_the_bar():
    root = parse({"type": "score", "key": "G", "notes": ["F#4", "F4", "F4", "F#4", "Bb4", "F#4"]})
    assert root.find(".//key/fifths").text == "1"
    acc = [(n.findtext("pitch/step"), n.findtext("pitch/alter"), n.findtext("accidental")) for _, n in notes_of(root)
           if n.find("pitch") is not None]
    assert acc == [("F", "1", None),          # in the key: nothing printed
                   ("F", None, "natural"),    # leaves the key: natural
                   ("F", None, None),         # same bar, already natural
                   ("F", "1", "sharp"),       # back to the key's F#: sharp needed in this bar
                   ("B", "-1", "flat"),       # new bar
                   ("F", "1", None)]          # new bar: the key applies again


def test_chords_get_a_whole_bar_names_under_them_and_low_notes_the_bass_clef():
    root = parse({"type": "score", "chords": [["C3", "E3", "G3"], ["F2", "A2", "C3"]], "names": ["I", "IV"]})
    ms = list(root.iter("measure"))
    assert len(ms) == 2 and root.find(".//clef/sign").text == "F"
    first = ms[0].findall("note")
    assert [n.find("chord") is not None for n in first] == [False, True, True]
    assert first[0].findtext("type") == "whole" and first[0].findtext("lyric/text") == "I"
    assert ms[1].find("print") is None                                # 2 bars per line: still the first line


def test_long_scores_wrap_two_bars_a_line_on_a_narrow_page():
    root = parse({"type": "score", "chords": [["C4", "E4", "G4"]] * 5})
    breaks = [m.get("number") for m in root.iter("measure") if m.find("print") is not None]
    assert breaks == ["3", "5"]
    assert root.find(".//page-layout/page-width").text == str(nt.PAGE_TENTHS)


def test_six_eight_and_rests():
    root = parse({"type": "score", "time": "6/8", "notes": ["C5", "r", "E5"], "durations": [1.5, 0.5, 1]})
    ns = notes_of(root)
    assert root.find(".//time/beat-type").text == "8"
    assert ns[0][1].findtext("type") == "quarter" and ns[0][1].find("dot") is not None
    assert ns[1][1].find("rest") is not None and ns[1][1].findtext("type") == "eighth"


def test_the_keyboard_fallback_lights_each_pitch_once_lowest_first():
    beat = {"type": "score", "chords": [["G4", "C4", "E4"], ["F4", "A4", "C4"]]}
    assert nt.keyboard_notes(beat) == ["C4", "E4", "F4", "G4", "A4"]
    scene = (ROOT / "pipeline" / "visuals" / "lesson_scene.py").read_text(encoding="utf-8")
    assert "def b_score(self, b, budget)" in scene and "keyboard_notes" in scene


def test_black_engraving_becomes_stage_ink_on_transparency(tmp_path):
    from PIL import Image
    page = Image.new("RGB", (40, 10), "white")
    page.paste((0, 0, 0), (0, 0, 20, 10))
    page.save(tmp_path / "page.png")
    assert nt.ink(tmp_path / "page.png", tmp_path / "ink.png", "#F4F1EA") == (40, 10)
    out = Image.open(tmp_path / "ink.png")
    assert out.mode == "RGBA" and out.getpixel((5, 5)) == (0xF4, 0xF1, 0xEA, 255) and out.getpixel((30, 5))[3] == 0


def test_musescore_runs_headless_with_our_style_trimmed():
    cmd = nt.command("MuseScore4.exe", Path("in score.musicxml"), Path("page.png"))
    assert cmd[cmd.index("-S") + 1].endswith("notation.mss") and cmd[cmd.index("-T") + 1] == "24"
    assert cmd[-1] == "in score.musicxml" and "<showMeasureNumber>0" in nt.STYLE.read_text(encoding="utf-8")


def test_a_score_is_engraved_once_and_cached(tmp_path, monkeypatch):
    from PIL import Image
    monkeypatch.setattr(nt, "exe", lambda cfg: "MuseScore4.exe")
    runs = []

    def fake(cmd, **kw):
        runs.append(cmd)
        Image.new("RGB", (300, 120), "white").save(cmd[cmd.index("-o") + 1].replace("page.png", "page-1.png"))
        return subprocess.CompletedProcess(cmd, 0, "", "")
    monkeypatch.setattr(nt.subprocess, "run", fake)
    beat = {"type": "score", "notes": ["C4", "E4", "G4"]}
    lib = tmp_path / "video creator" / "library"
    clip = nt.render({}, beat, lib, log=lambda m: None)
    assert clip["loop"] is True and (clip["w"], clip["h"]) == (300, 120) and clip["frames"].endswith("score.png")
    assert clip["records"][0]["engine"] == "musescore" and clip["records"][0]["commercial_ok"]
    assert nt.render({}, beat, lib, log=lambda m: None)["frames"] == clip["frames"] and len(runs) == 1
    assert nt.key(beat) != nt.key({**beat, "key": "F"})


def test_without_musescore_or_with_a_bad_beat_there_is_no_clip(monkeypatch):
    msgs = []
    assert nt.render({"engines": {"visuals": {"musescore": {"enabled": False}}}},
                     {"type": "score", "notes": ["C4"]}, Path("."), log=msgs.append) is None
    assert nt.render({}, {"type": "score"}, Path("."), log=msgs.append) is None
    assert any("keyboard" in m for m in msgs) and any("needs notes" in m for m in msgs)


@pytest.mark.skipif(not Path("C:/Program Files/MuseScore 4/bin/MuseScore4.exe").exists(), reason="needs MuseScore 4")
def test_musescore_really_engraves_a_compact_score(tmp_path):
    from PIL import Image
    clip = nt.render({}, {"type": "score", "chords": [["C4", "E4", "G4"], ["A3", "C4", "E4"], ["F3", "A3", "C4"],
                                                      ["G3", "B3", "D4", "F4"]], "names": ["I", "vi", "IV", "V7"]},
                     tmp_path, log=print)
    assert clip, "MuseScore produced nothing"
    im = Image.open(clip["frames"])
    assert im.mode == "RGBA" and 1.0 < clip["w"] / clip["h"] < 4          # two lines, not one long strip
    assert im.getextrema()[3][1] == 255 and im.getpixel((0, 0))[3] == 0     # ink on transparency
