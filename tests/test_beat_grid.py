"""Music beat grid for sound effects (pipeline/sound/beatgrid.py) and its use in the sfx stage."""
import json

from core import build
from sound import beatgrid

G = {"engine": "test", "beats": [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0], "downbeats": [1.0, 3.0]}


def test_effects_near_a_beat_move_onto_it_and_others_stay():
    occ = [{"tag": "pop", "at_s": 1.45, "why": "cue s01"}, {"tag": "pop", "at_s": 1.75, "why": "cue s01"},
           {"tag": "whoosh", "at_s": 2.95, "why": "transition"}, {"tag": "rise", "at_s": 2.05, "why": "cue s02",
                                                                 "on_word": "higher"}]
    out, moved = beatgrid.snap(occ, G, 0.12)
    assert moved == 2
    assert out[0]["at_s"] == 1.5 and out[0]["beat_from_s"] == 1.45
    assert out[1]["at_s"] == 1.75                                        # 0.25 s away: too far
    assert out[2]["at_s"] == 3.0                                         # transition onto the downbeat
    assert out[3]["at_s"] == 2.05                                        # on a spoken word: the voice wins


def test_transitions_use_bar_starts_or_none():
    occ = [{"tag": "whoosh", "at_s": 2.45, "why": "transition"}]
    assert beatgrid.snap([dict(occ[0])], G, 0.12, "downbeat")[1] == 0    # no downbeat near 2.45
    assert beatgrid.snap([dict(occ[0])], G, 0.12, "beat")[0][0]["at_s"] == 2.5
    assert beatgrid.snap([dict(occ[0])], G, 0.12, "off")[1] == 0


def test_never_before_its_segment_and_nothing_without_a_grid():
    occ = [{"tag": "pop", "at_s": 1.55, "why": "cue s02"}]
    assert beatgrid.snap(occ, G, 0.12, floors={"cue s02": 1.52})[1] == 0
    assert beatgrid.snap(occ, None)[1] == 0 and beatgrid.nearest(5, []) is None


def test_grid_is_cached_next_to_the_bed_and_none_without_engines(tmp_path, monkeypatch):
    wav = tmp_path / "music.wav"
    wav.write_bytes(b"RIFF")
    calls = []
    monkeypatch.setattr(beatgrid, "_beat_this", lambda w: (_ for _ in ()).throw(ImportError("no")))
    monkeypatch.setattr(beatgrid, "_librosa", lambda w: calls.append(w) or ([0.5, 1, 1.5, 2, 2.5], [0.5, 2.5], "librosa"))
    g = beatgrid.grid(wav)
    assert g["engine"] == "librosa" and (tmp_path / "music.beats.json").exists()
    beatgrid.grid(wav)
    assert len(calls) == 1
    monkeypatch.setattr(beatgrid, "_librosa", lambda w: (_ for _ in ()).throw(ImportError("no")))
    assert beatgrid.grid(wav, cache=False) is None
    assert beatgrid.grid(tmp_path / "missing.wav") is None


def _lesson(tmp_path, script):
    d = tmp_path / "01-x"
    (d / "build" / "en" / "voice").mkdir(parents=True)
    (d / "script.en.json").write_text(json.dumps(script), encoding="utf-8")
    return build.Lesson("01-x", d, {})


def test_sfx_stage_snaps_to_the_bed_and_puts_word_cues_on_the_word(tmp_path, monkeypatch):
    script = {"segments": [{"id": "s01", "narration": "Helium makes your voice higher.",
                            "sfx": [{"tag": "pop", "on_word": "higher"}, {"tag": "pop", "at": "middle"}]}]}
    L = _lesson(tmp_path, script)
    b = L.build_dir("en")
    (b / "timing.json").write_text(json.dumps({"lead_in_s": 0.15, "total_s": 4,
                                               "segments": [{"id": "s01", "start_s": 0.0, "speech_s": 2.0, "fit_s": 3.0}]}))
    (b / "music.wav").write_bytes(b"RIFF")
    (b / "voice" / "s01.wav").write_bytes(b"x")
    from core import wordline
    monkeypatch.setattr(wordline, "asr_words", lambda w, lang: [("Helium", 0, .4), ("makes", .4, .6), ("your", .6, .8),
                                                                ("voice", .8, 1.1), ("higher", 1.2, 1.7)])
    monkeypatch.setattr(beatgrid, "grid", lambda w: {"engine": "t", "beats": [1.0, 1.5, 2.0], "downbeats": [1.0]})
    cfg = {"audio": {"sfx": {"transitions": "none", "variety": False, "beat_snap": {"enabled": True}}},
           "qa": {"asr": True}}
    ctx = build.Ctx(cfg, tmp_path, {}, ["en"])
    occ = [{"tag": "pop", "at_s": 1.55, "why": "cue s01"}, {"tag": "pop", "at_s": 1.32, "why": "cue s01",
                                                             "on_word": "higher"}]
    out = build._beat_snap(cfg["audio"]["sfx"], L, "en", occ, {"s01": {"start_s": 0.0}}, print)
    assert [o["at_s"] for o in out] == [1.32, 1.5]
    assert build._word_time(ctx, L, "en", "s01", {"on_word": "higher"}, print) == 1.35
    assert (b / "words.json").exists()
    assert build._word_time(ctx, L, "en", "s01", {"on_word": "lower"}, print) is None
    params, ins, _ = build.STAGE_OBJS["sfx"].plan(ctx, L, "en")
    assert b / "music.wav" in ins and b / "voice" / "s01.wav" in ins     # the cache sees the bed and the takes
