from core import captions

LINE = ("A sine wave is the simplest sound there is. It has one frequency, and nothing else, "
        "which is why engineers use it to test every speaker and microphone.")


def test_cues_are_short_and_cover_the_line_in_order():
    cs = captions.cues([{"start": 1.0, "end": 9.0, "text": LINE}])
    assert len(cs) >= 3
    assert cs[0]["start"] == 1.0 and cs[-1]["end"] == 9.0
    for c in cs:
        assert all(len(row) <= 42 for row in c["text"].split("\n")) and c["text"].count("\n") <= 1
    assert all(a["end"] <= b["start"] for a, b in zip(cs, cs[1:]))
    assert " ".join(c["text"].replace("\n", " ") for c in cs) == LINE
    assert cs[0]["text"].replace("\n", " ").endswith("there is.")        # a sentence end closes the first cue


def test_word_timings_move_the_cue_boundaries():
    words = LINE.split()
    late = [(5.0 + i * 0.1, 5.05 + i * 0.1) for i in range(len(words))]   # narrator starts late, speaks fast
    cs = captions.cues([{"start": 1.0, "end": 9.0, "text": LINE, "words": late}])
    assert cs[1]["start"] > 5.0


def test_srt_and_vtt_formats():
    cs = [{"start": 0.5, "end": 61.25, "text": "one\ntwo"}]
    assert captions.srt(cs) == "1\n00:00:00,500 --> 00:01:01,250\none\ntwo\n"
    assert captions.vtt(cs).startswith("WEBVTT\n\n00:00:00.500 --> 00:01:01.250\none\ntwo")


def test_short_lines_stay_on_one_line():
    assert captions.cues([{"start": 0, "end": 2, "text": "Hello there."}])[0]["text"] == "Hello there."


def test_no_cue_is_a_single_word():
    line = "Every speaker and every microphone is tested with one pure frequency called sine"
    assert len(captions._chunks(line.split(), 20, 2)[-1][0]) == 1        # would end on a lone word
    cs = captions.cues([{"start": 0, "end": 6, "text": line}], max_chars=20, max_lines=2)
    assert all(len(c["text"].split()) > 1 for c in cs)
    assert " ".join(c["text"].replace("\n", " ") for c in cs) == line
    assert all(a["end"] <= b["start"] for a, b in zip(cs, cs[1:]))


def test_a_lone_word_does_not_borrow_across_a_sentence_end():
    cs = captions.cues([{"start": 0, "end": 3, "text": "This is the first sentence here. Listen"}],
                       max_chars=42)
    assert cs[0]["text"].endswith("here.") and cs[-1]["text"] == "Listen"
