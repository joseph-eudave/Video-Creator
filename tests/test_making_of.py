"""Proof of process kept with every video ready to publish, and the channel About text (research 2026-12-20,
suggestion 5)."""
import hashlib
import json
import re
from pathlib import Path

from core import makingof, outbox, owner_input

ROOT = Path(__file__).resolve().parents[1]


def put(p: Path, data: bytes = b"x") -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return p


def topic(tmp_path: Path) -> Path:
    t = tmp_path / "video creator" / "topics" / "filters"
    put(t / "topic.json", b'{"topic": "Filters"}')
    put(t / "plan.json", b'{"lessons": [{"id": "01-cutoff"}]}')
    L = t / "lessons" / "01-cutoff"
    for f in ("script.en.json", "script.es.json", "review.en.json", "sources.en.md", "history/script.en.1.json",
              "edits/20261221-100000-en.json"):
        put(L / f, f.encode())
    b = L / "build" / "en"
    for f in ("timing.json", "voice-check.json", "licences.json", "qa.json", "deliver.json", "logs/visuals.log",
              "review/review.json", "review/round-01/auto.json", "review/round-01/TASK.md", "review/round-01/frame0.png",
              "review/round-01/contact.png", "render.mp4", "clips/s01.mp4"):
        put(b / f, f.encode())
    put(L / "voice" / "en" / "s01.wav", b"RIFF take")
    put(L / "voice" / "es" / "s01.wav", b"RIFF otra")
    pub = t / "out" / "publish" / "01-cutoff-en"
    put(pub / "package.json", json.dumps({"video": "01-cutoff-en.mp4", "title": "Cutoff"}).encode())
    put(pub / "description.txt", b"desc")
    put(pub / "01-cutoff-en.mp4", b"video")
    owner_input.add(L, "opinion", "I set the cutoff by ear first.")
    return t


def test_record_has_the_process_files_and_not_the_heavy_renders(tmp_path):
    t = topic(tmp_path)
    rels = {rel for _, rel in makingof.sources(t, "01-cutoff", "en")}
    for want in ("topic/topic.json", "topic/plan.json", "lesson/script.en.json", "lesson/review.en.json",
                 "lesson/sources.en.md", "lesson/owner_input.json", "lesson/history/script.en.1.json",
                 "lesson/edits/20261221-100000-en.json", "build/timing.json", "build/logs/visuals.log",
                 "build/review/review.json", "build/review/round-01/frame0.png", "voice/s01.wav",
                 "publish/package.json", "publish/description.txt"):
        assert want in rels, want
    assert not {r for r in rels if r.endswith(".mp4") or "contact.png" in r}
    assert not {r for r in rels if "otra" in r}                      # only this language's takes


def test_export_writes_the_record_with_a_manifest_and_keeps_it(tmp_path):
    t = topic(tmp_path)
    out = tmp_path / "video creator" / "output"
    cfg = {"output": {"folder": str(out)}}
    r = outbox.export(cfg, t, "01-cutoff", "en", log=lambda *_: None)
    rec = out / "filters" / r["files"]["making_of"]
    man = json.loads((rec / "MANIFEST.json").read_text(encoding="utf-8"))
    assert man["owner_input"]["ok"] and man["lesson"] == "01-cutoff"
    f = next(x for x in man["files"] if x["file"] == "lesson/script.en.json")
    assert f["sha256"] == hashlib.sha256(b"script.en.json").hexdigest()
    readme = (rec / "README.md").read_text(encoding="utf-8")
    assert "I set the cutoff by ear first." in readme and "appeal" in readme
    import shutil
    shutil.rmtree(t)                                                  # topics/ cleaned up: the record stays
    assert (rec / "lesson" / "script.en.json").exists()
    assert sorted(p.name for p in (out / "filters").glob("*.mp4")) == ["01-cutoff-en.mp4"]


def test_too_large_files_are_listed_not_copied(tmp_path, monkeypatch):
    t = topic(tmp_path)
    monkeypatch.setattr(makingof, "MAX_BYTES", 5)
    rec = makingof.write(t, "01-cutoff", "en", tmp_path / "out", log=lambda *_: None)
    man = json.loads((rec / "MANIFEST.json").read_text(encoding="utf-8"))
    big = [x for x in man["files"] if x.get("not_copied")]
    assert big and not (rec / big[0]["file"]).exists()
    assert makingof.write(t, "02-none", "fr", tmp_path / "out") is not None    # topic files alone still recorded


def _about(lang: str) -> str:
    md = (ROOT / "docs" / "channel" / "about.md").read_text(encoding="utf-8")
    return re.search(rf"<!-- about:{lang} -->\n(.*?)\n<!-- /about:{lang} -->", md.replace("\r\n", "\n"), re.S).group(1)


def test_about_text_fits_youtube_and_says_who_and_how():
    for lang, who in (("en", "made by Joseph"), ("es", "lo hace Joseph")):
        text = _about(lang)
        assert 200 < len(text) <= 1000, (lang, len(text))
        assert who in text and "sinwav.es" in text
    assert "AI" in _about("en") and "IA" in _about("es")
    steps = (ROOT / "docs" / "channel" / "youtube-studio-steps.md").read_text(encoding="utf-8")
    assert "docs/channel/about.md" in steps and "Customization" in steps
