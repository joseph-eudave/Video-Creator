"""The owner's own part in every lesson (research 2026-12-20, suggestion 1): recorded, shown, required to publish."""
import json
from pathlib import Path

import pytest

from core import config, editor, outbox, owner_input


def lesson(tmp_path: Path, topic: str = "filters", lid: str = "01-cutoff") -> Path:
    d = tmp_path / "video creator" / "topics" / topic / "lessons" / lid
    d.mkdir(parents=True)
    return d


def test_a_line_counts_an_approval_alone_does_not(tmp_path):
    d = lesson(tmp_path)
    assert owner_input.status(d)["ok"] is False
    assert "MISSING" in owner_input.status(d)["summary"]
    owner_input.add(d, "approval", "watched it, fine")
    assert owner_input.status(d)["ok"] is False
    e = owner_input.add(d, "opinion", "  I cut 200 Hz   on every vocal first ", lang="en", segment="s04")
    assert e["text"] == "I cut 200 Hz on every vocal first" and e["segment"] == "s04"
    st = owner_input.status(d)
    assert st["ok"] and st["kinds"] == ["opinion"] and st["count"] == 1
    assert len(owner_input.entries(d)) == 2                            # nothing earlier is lost


def test_bad_input_is_refused(tmp_path):
    d = lesson(tmp_path)
    for kind, text, lang in (("rant", "x", None), ("line", "   ", None), ("line", "x" * 700, None),
                             ("line", "ok", "../")):
        with pytest.raises(ValueError):
            owner_input.add(d, kind, text, lang=lang)
    with pytest.raises(FileNotFoundError):
        owner_input.add(tmp_path / "nope", "line", "x")


def test_writer_gets_lines_opinions_and_examples_only(tmp_path):
    d = lesson(tmp_path)
    owner_input.add(d, "example", "On my last mix the kick masked the bass at 60 Hz")
    owner_input.add(d, "rewrite", "Editor proposal e1")
    owner_input.add(d, "approval", "ok")
    assert owner_input.for_writer(d) == [{"kind": "example", "text": "On my last mix the kick masked the bass at 60 Hz"}]
    from brain import prompts
    w = prompts.write_en({"id": "01-x", "owner_input": owner_input.for_writer(d)}, "", 150, 2.7, "", {})
    assert "OWNER INPUT" in w and "kick masked the bass" in w


def test_an_applied_editor_rewrite_records_itself(tmp_path):
    d = lesson(tmp_path)
    sc = {"title": "t", "segments": [{"id": "s01", "narration": "Old line."}]}
    (d / "script.en.json").write_text(json.dumps(sc), encoding="utf-8")
    from core import build
    (d / editor.EDITS_DIR).mkdir(parents=True)
    prop = {"id": "20261221-100000-en", "lang": "en", "request": "say it plainer", "base": build.script_hash(sc),
            "changes": [{"id": "s01", "before": sc["segments"][0], "after": {"id": "s01", "narration": "New line."}}]}
    (d / editor.EDITS_DIR / f"{prop['id']}.json").write_text(json.dumps(prop), encoding="utf-8")
    editor.apply(d, prop["id"])
    es = owner_input.entries(d)
    assert es and es[-1]["kind"] == "rewrite" and "say it plainer" in es[-1]["text"] and es[-1]["segment"] == "s01"
    assert owner_input.status(d)["ok"]


def _package(root: Path, lid: str, status: str = "approved") -> Path:
    f = root / "topics" / "filters" / "out" / "publish" / f"{lid}-en" / "package.json"
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps({"lesson": lid, "language": "en", "title": lid, "status": status}), encoding="utf-8")
    return f


def test_publish_holds_a_lesson_without_owner_input(tmp_path, monkeypatch):
    from publish import postiz
    root = tmp_path / "video creator"
    lesson(tmp_path, lid="01-cutoff")
    mine = lesson(tmp_path, lid="02-slope")
    owner_input.add(mine, "line", "A steeper slope is not always better.")
    _package(root, "01-cutoff")
    _package(root, "02-slope")
    monkeypatch.setattr(postiz, "ROOT", root)
    cfg = {"publishing": {"postiz": {"accounts": {"tiktok": {"en": "int-1"}}}}}
    assert [Path(i["package"]).parent.name for i in postiz.plan(cfg)] == ["02-slope-en"]
    assert postiz.held(cfg) == ["filters/01-cutoff-en"]
    off = {"publishing": {**cfg["publishing"], "owner_input_required": False}}
    assert len(postiz.plan(off)) == 2 and postiz.held(off) == []
    assert config.load()["publishing"]["owner_input_required"] is True       # on in the shared config


def test_ready_md_shows_owner_input(tmp_path, monkeypatch):
    root = tmp_path / "video creator"
    tdir = root / "topics" / "filters"
    d = lesson(tmp_path, lid="01-cutoff")
    lesson(tmp_path, lid="02-slope")
    owner_input.add(d, "opinion", "Cut before you boost.")
    out = root / "output" / "filters"
    out.mkdir(parents=True)
    for lid in ("01-cutoff", "02-slope"):
        (out / f"{lid}-en.mp4").write_bytes(b"v")
    md = outbox.write_index({"output": {"folder": str(root / "output")}}, tdir).read_text(encoding="utf-8")
    assert "| Owner input |" in md
    assert "01-cutoff-en.mp4` |" in md and "yes: opinion" in md and "MISSING" in md


def test_gui_records_owner_input_with_checked_ids(tmp_path, monkeypatch):
    from gui import server
    root = tmp_path / "video creator"
    d = lesson(tmp_path)
    monkeypatch.setattr(server, "ROOT", root)
    st = server.add_owner_input({"slug": "filters", "lesson": "01-cutoff", "lang": "en", "kind": "line",
                                 "text": "I learned this on a broken mixer."})
    assert st["ok"] and owner_input.entries(d)[0]["by"] == "owner (gui)"
    for bad in ({"slug": "../x", "lesson": "01-cutoff", "lang": "en", "text": "x"},
                {"slug": "filters", "lesson": "01-cutoff", "lang": "en", "kind": "nope", "text": "x"}):
        with pytest.raises(ValueError):
            server.add_owner_input(bad)
    html = (Path(__file__).resolve().parents[1] / "pipeline" / "gui" / "static" / "index.html").read_text(encoding="utf-8")
    assert "/api/owner_input" in html


def test_cli_records_and_reports(tmp_path, capsys):
    import vc
    d = lesson(tmp_path)
    topic = d.parents[1]
    assert vc.main(["owner", str(topic), "--lesson", "01"]) == 1
    assert vc.main(["owner", str(topic), "--lesson", "01", "--kind", "example", "--text", "My own mix."]) == 0
    assert owner_input.status(d)["ok"]
    assert "recorded example" in capsys.readouterr().out
