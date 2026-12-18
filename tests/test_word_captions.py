"""Word-by-word burned captions (captions.burned.style "words"): the word being said lights up.

Built into our own Manim captions instead of pycaps (MIT): pycaps transcribes again with Whisper, renders
through a Playwright browser and re-encodes the finished video, while the scene already knows every word
and the narrator's takes give their timing."""
import json
from pathlib import Path

from core import build, captions

LONG = "The network checks every payment. Thousands of computers keep the same copy of the ledger."
SCRIPT = {"segments": [{"id": "s01", "narration": "Bitcoin is a shared ledger."},
                       {"id": "s02", "narration": LONG}]}
TIMING = {"lead_in_s": 0.15, "segments": [
    {"id": "s01", "start_s": 0.0, "speech_s": 2.0, "fit_s": 2.6},
    {"id": "s02", "start_s": 2.6, "speech_s": 6.0, "fit_s": 6.6}]}


def test_each_cue_carries_the_start_of_each_of_its_words():
    cues = captions.scene_cues(TIMING, SCRIPT, 26, 1, with_words=True)
    for sid, seg in zip(("s01", "s02"), SCRIPT["segments"]):
        got = cues[sid]
        assert " ".join(t for _, t, _ in got) == seg["narration"]
        for at, text, starts in got:
            assert len(starts) == len(text.split())
            assert starts == sorted(starts) and all(s >= 0 for s in starts)
        flat = [s for _, _, st in got for s in st]
        assert flat == sorted(flat) and flat[-1] < 6.6
    assert cues["s01"][0][0] == 0.0 and cues["s01"][0][2][0] >= 0.15     # shown at once, first word with the voice


def test_the_plain_style_keeps_two_item_cues():
    assert all(len(c) == 2 for c in captions.scene_cues(TIMING, SCRIPT, 26, 1)["s02"])


def test_the_narrators_own_word_times_win_over_the_text_length():
    heard = {"s01": [(0.0, 0.3), (0.9, 1.0), (1.05, 1.1), (1.2, 1.5), (1.6, 1.9)]}       # a long pause after "Bitcoin"
    by_len = captions.scene_cues(TIMING, SCRIPT, 26, 1, with_words=True)["s01"]
    by_ear = captions.scene_cues(TIMING, SCRIPT, 26, 1, words=heard, with_words=True)["s01"]
    starts = [s for _, _, st in by_ear for s in st]
    assert starts == [0.15, 1.05, 1.2, 1.35, 1.75]
    assert [s for _, _, st in by_len for s in st] != starts


def test_word_glyph_spans_skip_spaces_and_follow_lines():
    assert captions.glyph_spans(["Bitcoin is a"]) == [(0, 0, 7), (0, 7, 9), (0, 9, 10)]
    assert captions.glyph_spans(["shared", "ledger. ¿qué?"]) == [(0, 0, 6), (1, 0, 7), (1, 7, 12)]


def test_the_active_word_follows_the_clock():
    starts = [0.15, 0.6, 1.1]
    assert [captions.active_word(starts, t) for t in (0.0, 0.15, 0.59, 0.6, 5.0)] == [-1, 0, 0, 1, 2]
    assert captions.active_word([], 1.0) == -1


def _ctx(burned, word_timing="asr"):
    return build.Ctx({"captions": {"burned": burned, "word_timing": word_timing}}, Path("."), {}, ["en"])


def test_the_style_is_part_of_the_render_settings_and_unknown_styles_fall_back():
    assert build._burned_cues(_ctx({}))["style"] == "phrase"
    assert build._burned_cues(_ctx({"style": "words"}))["style"] == "words"
    assert build._burned_cues(_ctx({"style": "bouncy"}))["style"] == "phrase"


def _lesson(tmp_path):
    d = tmp_path / "video creator" / "01-x"
    d.mkdir(parents=True)
    (d / "script.en.json").write_text(json.dumps(SCRIPT), encoding="utf-8")
    voice = d / "build" / "en" / "voice"
    voice.mkdir(parents=True)
    for sid in ("s01", "s02"):
        (voice / f"{sid}.wav").write_bytes(b"RIFF" + sid.encode())
    return build.Lesson("01-x", d, {})


def test_word_times_come_from_the_takes_once_and_are_reused(tmp_path, monkeypatch):
    L = _lesson(tmp_path)
    calls = []

    def heard(wav, lang):
        calls.append(Path(wav).name)
        return [(0.0, 0.2), (0.3, 0.5)]
    monkeypatch.setattr(captions, "words_for", heard)
    out = build.scene_words(_ctx({"style": "words"}), L, "en", log=lambda m: None)
    assert out == L.build_dir("en") / "words.json"
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["words"]["s01"] == [[0.0, 0.2], [0.3, 0.5]] and sorted(calls) == ["s01.wav", "s02.wav"]
    assert build.scene_words(_ctx({"style": "words"}), L, "en", log=lambda m: None) == out
    assert len(calls) == 2                                              # unchanged takes: not transcribed again


def test_no_word_file_for_the_phrase_style_or_without_asr(tmp_path, monkeypatch):
    L = _lesson(tmp_path)
    monkeypatch.setattr(captions, "words_for", lambda wav, lang: None)
    notes = []
    assert build.scene_words(_ctx({"style": "phrase"}), L, "en", log=notes.append) is None
    assert build.scene_words(_ctx({"style": "words"}, word_timing="length"), L, "en", log=notes.append) is None
    assert build.scene_words(_ctx({"style": "words"}), L, "en", log=notes.append) is None
    assert any("faster-whisper" in n for n in notes) and not (L.build_dir("en") / "words.json").exists()


def test_the_scene_reads_the_style_and_lights_words_by_glyph():
    src = (Path(__file__).resolve().parents[1] / "pipeline" / "visuals" / "lesson_scene.py").read_text(encoding="utf-8")
    assert 'os.environ.get("VC_CAPTION_STYLE", "phrase")' in src and "with_words=CAPTION_STYLE ==" in src
    assert "glyph_spans(" in src and "active_word(" in src and "t.src = line" in src


def test_cues_switch_by_opacity_not_by_removal():
    """Cairo fixes the list of moving mobjects when a play/wait starts: a cue removed from the holder mid-wait
    was still drawn under the next one (seen in renders of both styles)."""
    src = (Path(__file__).resolve().parents[1] / "pipeline" / "visuals" / "lesson_scene.py").read_text(encoding="utf-8")
    body = src[src.index("    def captions_for(self, seg):"):src.index("    def word_glyphs(")]
    assert "m.remove(" not in body and "show(due, True)" in body
