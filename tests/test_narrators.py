"""Named narrators (core/narrators.py): choose a recorded voice per language, import or replace its take safely."""
import json
import wave
from pathlib import Path

import pytest

from core import build, config, narrators
from gui import server


def _wav(p: Path, seconds: float = 1.0, rate: int = 44100) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x00" * int(seconds * rate))
    return p


def _voice(p: Path, text: str = "hola") -> Path:
    _wav(p)
    p.with_suffix(".txt").write_text(text, encoding="utf-8")
    return p


def _cfg(tmp_path, narrator=None):
    v = {"drama3": {"anchors": {"default": str(tmp_path / "voices" / "<lang>" / "anchor.wav")}}}
    if narrator is not None:
        v["narrator"] = narrator
    return {"languages": ["en", "es"], "engines": {"voice": v}}


def test_unset_or_anchor_means_the_channel_voice(tmp_path):
    a = _voice(tmp_path / "voices" / "es" / "anchor.wav")
    assert build.anchor_path(_cfg(tmp_path), "es") == a
    assert build.anchor_path(_cfg(tmp_path, {"es": "anchor"}), "es") == a


def test_a_chosen_narrator_is_used_for_its_language_only(tmp_path):
    a_en = _voice(tmp_path / "voices" / "en" / "anchor.wav")
    _voice(tmp_path / "voices" / "es" / "anchor.wav")
    j = _voice(tmp_path / "voices" / "es" / "joseph.wav")
    cfg = _cfg(tmp_path, {"es": "joseph"})
    assert build.anchor_path(cfg, "es") == j
    assert build.anchor_path(cfg, "en") == a_en
    assert narrators.choices(cfg, "es") == ["anchor", "joseph", "en/anchor"]
    assert narrators.choices(cfg, "en") == ["anchor", "es/anchor", "es/joseph"]


def test_any_voice_can_read_any_language(tmp_path):
    _voice(tmp_path / "voices" / "en" / "anchor.wav")
    j = _voice(tmp_path / "voices" / "es" / "joseph.wav")
    cfg = _cfg(tmp_path, {"en": "es/joseph"})
    assert build.anchor_path(cfg, "en") == j
    assert narrators.normalize("es/joseph", "es") == "joseph" and narrators.normalize("es/joseph", "en") == "es/joseph"


def test_a_missing_chosen_narrator_stops_instead_of_mixing_voices(tmp_path):
    _voice(tmp_path / "voices" / "es" / "anchor.wav")
    _wav(tmp_path / "voices" / "es" / "joseph.wav")                  # no transcript: not ready
    cfg = _cfg(tmp_path, {"es": "joseph"})
    with pytest.raises(RuntimeError, match="narrator 'joseph'.*--import"):
        build.anchor_path(cfg, "es")
    assert "joseph" not in narrators.choices(cfg, "es")
    langs = {x["code"]: x["ready"] for x in build.voice_languages(cfg)}
    assert langs["es"] is False


def test_bad_narrator_name_is_refused(tmp_path):
    with pytest.raises(RuntimeError, match="not a narrator name"):
        build.anchor_path(_cfg(tmp_path, {"es": "../en/anchor"}), "es")


def test_changing_the_narrator_changes_the_voice_stage_inputs(tmp_path):
    _voice(tmp_path / "voices" / "es" / "anchor.wav")
    _voice(tmp_path / "voices" / "es" / "joseph.wav")
    d = tmp_path / "01-x"
    d.mkdir()
    (d / "script.es.json").write_text(json.dumps({"segments": [{"id": "s01", "narration": "Hola."}]}), encoding="utf-8")
    L = build.Lesson("01-x", d, {})

    def ins(cfg):
        cfg["engines"]["voice"].update({"default": "drama3", "fallback": None})
        cfg["engines"]["voice"]["drama3"].update({"model": "m.gguf", "runtime": "cli.exe", "seed": 123})
        _, inputs, _ = build.STAGE_OBJS["voice"].plan(build.Ctx(cfg, Path("."), {}, ["es"]), L, "es")
        return [p.name for p in inputs]
    assert ins(_cfg(tmp_path)) == ["anchor.wav", "anchor.txt"]
    assert ins(_cfg(tmp_path, {"es": "joseph"})) == ["joseph.wav", "joseph.txt"]   # its hash re-voices the lesson


def _fake_ffmpeg(cmd, **_):
    _wav(Path(cmd[-1]), seconds=21.0)
    return type("R", (), {"returncode": 0, "stderr": ""})()


def test_import_trims_transcribes_and_sets_the_old_take_aside(tmp_path):
    cfg = _cfg(tmp_path)
    src = _wav(tmp_path / "in" / "Dec 20 at 5-35 PM take.wav", 23.0)
    old = _voice(tmp_path / "voices" / "es" / "joseph.wav", "texto viejo")
    r = narrators.import_take(cfg, "es", "joseph", src, run=_fake_ffmpeg, asr=lambda w, lang, size: "Hola, soy Joseph.")
    assert r["wav"] == old and r["txt"].read_text(encoding="utf-8") == "Hola, soy Joseph."
    assert r["seconds"] == 21.0 and r["warnings"] == []
    kept = sorted(p.name for p in (tmp_path / "voices" / "es" / "old").iterdir())
    assert len(kept) == 2 and kept[0].startswith("joseph-") and kept[0].endswith(".txt")
    assert (tmp_path / "voices" / "es" / "old" / kept[0]).read_text(encoding="utf-8") == "texto viejo"
    assert not list((tmp_path / "voices" / "es").glob(".*import*"))


def test_import_uses_given_text_and_warns_on_length(tmp_path):
    def short(cmd, **_):
        _wav(Path(cmd[-1]), seconds=4.0)
        return type("R", (), {"returncode": 0, "stderr": ""})()

    def no_asr(*_):
        raise AssertionError("ASR must not run when --text is given")
    r = narrators.import_take(_cfg(tmp_path), "es", "joseph", _wav(tmp_path / "t.wav"), text="Hola.", run=short, asr=no_asr)
    assert r["text"] == "Hola." and "4.0 s" in r["warnings"][0]


@pytest.mark.parametrize("name", ["anchor", "Joseph", "../x", ""])
def test_import_refuses_bad_names(tmp_path, name):
    with pytest.raises(ValueError):
        narrators.import_take(_cfg(tmp_path), "es", name, _wav(tmp_path / "t.wav"), run=_fake_ffmpeg, asr=lambda *a: "x")


def test_trim_command_is_mono_44k_and_trims_both_ends():
    cmd = narrators.trim_cmd(Path("a b.wav"), Path("o.wav"))
    af = cmd[cmd.index("-af") + 1]
    assert af.count("silenceremove") == 2 and af.count("areverse") == 2
    assert cmd[cmd.index("-ac") + 1] == "1" and cmd[cmd.index("-ar") + 1] == "44100"


def _gui(tmp_path, monkeypatch):
    (tmp_path / "config").mkdir()
    base = _cfg(tmp_path)
    (tmp_path / "config" / "pipeline.json").write_text(json.dumps(base), encoding="utf-8")
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(server, "ROOT", tmp_path)
    _voice(tmp_path / "voices" / "es" / "anchor.wav")
    _voice(tmp_path / "voices" / "es" / "joseph.wav")
    return tmp_path / "config"


def test_gui_narrator_choice_goes_to_the_local_file(tmp_path, monkeypatch):
    cfg_dir = _gui(tmp_path, monkeypatch)
    st = server.settings_state(config.load())
    assert st["narrators"]["languages"] == {"en": "anchor", "es": "anchor"} and st["narrators"]["selected"] is None
    assert [v["id"] for v in st["narrators"]["voices"]] == ["es/anchor", "es/joseph"]
    assert st["narrators"]["voices"][1]["samples"] == {"es": False, "en": False}
    server.save_settings({"narrator": ""})                               # nothing chosen: nothing changes
    st = server.save_settings({"narrator": "es/joseph"})                 # one pick, every language
    assert st["narrators"]["languages"] == {"es": "joseph", "en": "es/joseph"}
    assert st["narrators"]["selected"] == "es/joseph"
    assert json.loads((cfg_dir / "pipeline.local.json").read_text())["engines"]["voice"]["narrator"] == \
        {"es": "joseph", "en": "es/joseph"}
    with pytest.raises(ValueError, match="no narrator 'nobody'"):
        server.save_settings({"narrator": "nobody"})


def test_cli_use_writes_the_local_file(tmp_path, monkeypatch):
    cfg_dir = _gui(tmp_path, monkeypatch)
    import vc
    monkeypatch.setattr(vc, "config", config)
    assert vc.main(["narrator", "--use", "joseph"]) == 0                 # no --lang: found by its name
    assert config.load()["engines"]["voice"]["narrator"] == {"es": "joseph", "en": "es/joseph"}
    narrators.set_selected("anchor", "es")                               # one generated voice, not one per language
    assert config.load()["engines"]["voice"]["narrator"] == {"es": "anchor", "en": "es/anchor"}
    assert "narrator" not in json.loads((cfg_dir / "pipeline.json").read_text())["engines"]["voice"]
    with pytest.raises(ValueError):
        narrators.set_selected("nobody", "es")


def test_one_voice_for_every_language_prefers_the_persons_own_take(tmp_path):
    for f in ("en/anchor", "es/anchor", "es/joseph"):
        _voice(tmp_path / "voices" / f"{f}.wav")
    cfg = _cfg(tmp_path, {"en": "anchor", "es": "anchor"})
    assert narrators.in_use(cfg) is None                                 # two different generated voices
    cfg["engines"]["voice"]["qwen3-tts"] = {"languages": {"pt": "Portuguese"}}
    assert narrators.everywhere(cfg, "es/joseph") == {"en": "es/joseph", "es": "joseph", "pt": "es/joseph"}
    assert narrators.everywhere(cfg, "en/anchor")["es"] == "en/anchor"
    _voice(tmp_path / "voices" / "en" / "joseph.wav")
    picks = narrators.everywhere(cfg, "es/joseph")
    assert picks["en"] == "joseph" and picks["pt"] == "es/joseph"
    cfg["engines"]["voice"]["narrator"] = picks
    assert narrators.in_use(cfg) == "en/joseph"


def test_samples_are_made_per_voice_and_follow_the_take(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    _voice(tmp_path / "voices" / "en" / "anchor.wav")
    j = _voice(tmp_path / "voices" / "es" / "joseph.wav")
    cfg = _cfg(tmp_path)
    cfg["engines"]["voice"]["drama3"].update({"model": "m.gguf", "runtime": "cli.exe"})
    assert len(narrators.samples_todo(cfg)) == 4                     # 2 voices x es/en
    calls = []

    def fake(cmd, **_):
        calls.append(cmd)
        if cmd[0] == "powershell":
            out = Path(cmd[cmd.index("-OutDir") + 1])
            for seg in json.loads(Path(cmd[cmd.index("-ScriptFile") + 1]).read_text(encoding="utf-8"))["segments"]:
                _wav(out / f"{seg['id']}.wav", 12.0)
            Path(cmd[cmd.index("-StatusFile") + 1]).write_text('{"ok": true}', encoding="utf-8")
        else:
            assert cmd[cmd.index("-t") + 1] == "10.0"
            _wav(Path(cmd[-1]), 10.0)
        return type("R", (), {"returncode": 0, "stderr": ""})()
    made = narrators.make_samples(cfg, log=lambda *_: None, run=fake)
    assert sorted(p.name for p in made) == ["en-anchor.en.wav", "en-anchor.es.wav", "es-joseph.en.wav", "es-joseph.es.wav"]
    assert sum(c[0] == "powershell" for c in calls) == 2              # one Drama 3 load per voice
    assert narrators.samples_todo(cfg) == []
    j.with_suffix(".txt").write_text("otra toma", encoding="utf-8")    # take replaced: its samples are stale
    assert {(v["id"], lang) for v, lang in narrators.samples_todo(cfg)} == {("es/joseph", "es"), ("es/joseph", "en")}


def test_gui_serves_only_well_formed_sample_requests(tmp_path, monkeypatch):
    _gui(tmp_path, monkeypatch)
    cfg = config.load()
    assert narrators.sample_file(cfg, "es/joseph", "en").name == "es-joseph.en.wav"
    with pytest.raises(RuntimeError):
        narrators.sample_file(cfg, "es/../../x", "en")


# ----------------------------------------------------------------------------- the owner's voice (research 2026-12-20)
def test_owner_voice_waits_for_his_approval_in_the_shared_config():
    ov = narrators.owner_voice(config.load())
    assert ov["name"] == "joseph" and ov["approved_at"] is None          # nobody approved it for him


def test_approve_sets_both_languages_from_his_spanish_take_and_revoke_goes_back(tmp_path, monkeypatch):
    cfg_dir = _gui(tmp_path, monkeypatch)
    picks = narrators.approve("joseph", ["en", "es"], config.load(), when="2026-12-21T10:00:00")
    assert picks == {"en": "es/joseph", "es": "joseph"}                  # no English take: the Spanish one reads it
    local = json.loads((cfg_dir / "pipeline.local.json").read_text())["engines"]["voice"]
    assert local["narrator"] == {"en": "es/joseph", "es": "joseph"}
    assert local["owner_voice"] == {"name": "joseph", "approved_at": "2026-12-21T10:00:00", "languages": picks}
    assert "owner_voice" not in json.loads((cfg_dir / "pipeline.json").read_text())["engines"]["voice"]
    assert narrators.path(config.load(), "en") == tmp_path / "voices" / "es" / "joseph.wav"
    _voice(tmp_path / "voices" / "en" / "joseph.wav", "hello")           # his own English take, when he records one
    assert narrators.approve("joseph", ["en"], config.load())["en"] == "joseph"
    assert narrators.revoke() == ["en", "es"]
    v = config.load()["engines"]["voice"]
    assert v["narrator"] == {"en": "anchor", "es": "anchor"} and v["owner_voice"]["approved_at"] is None


def test_approve_is_refused_without_a_take(tmp_path, monkeypatch):
    _gui(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="no take of 'maria'"):
        narrators.approve("maria", ["es"], config.load())
    with pytest.raises(ValueError):
        narrators.approve("anchor", ["es"], config.load())


def test_cli_approve(tmp_path, monkeypatch, capsys):
    import vc
    _gui(tmp_path, monkeypatch)
    monkeypatch.setattr(vc, "config", config)
    assert vc.main(["narrator", "--approve", "joseph", "--langs", "es"]) == 0
    assert config.load()["engines"]["voice"]["narrator"] == {"es": "joseph"}
    assert vc.main(["narrator", "--revoke"]) == 0
    assert config.load()["engines"]["voice"]["narrator"] == {"es": "anchor"}
    assert "AI-use box" in capsys.readouterr().out


def test_cloned_owner_voice_ticks_the_ai_use_box(tmp_path, monkeypatch):
    from publish import disclosure
    _gui(tmp_path, monkeypatch)
    narrators.approve("joseph", ["en", "es"], config.load())
    cfg = config.load()
    for lang in ("en", "es"):
        voice = disclosure.narrator_id(cfg, tmp_path, lang)
        assert disclosure.decide(cfg, {"segments": []}, voice, lang)["tick"]


def test_his_test_folder_is_ignored_by_git():
    gi = (Path(__file__).resolve().parents[1] / ".gitignore").read_text(encoding="utf-8")
    assert "library/voices/joseph/" in gi
