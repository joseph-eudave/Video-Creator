"""Phase 7: explicit privacy, configurable rate, horizontal YouTube upload, thumbnail prompt, ComfyUI template,
analytics totals. No network: Postiz calls are faked."""
import io
import json
import sqlite3
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from core import analytics, config
from engines import comfyui
from publish import postiz, thumbs


@pytest.fixture(autouse=True)
def _owner_input_given(monkeypatch):
    """These tests are about scheduling, not the owner-input hold (tests/test_owner_input.py covers that)."""
    from publish import postiz
    monkeypatch.setattr(postiz, "held_for_owner_input", lambda *a, **k: False)


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def cfg():
    return config.load()


# ----------------------------------------------------------------------------- privacy
def test_privacy_is_private_by_default_and_always_sent(cfg):
    assert postiz.privacy(cfg, "youtube") == "private"
    assert postiz.privacy(cfg, "tiktok") == "SELF_ONLY"
    assert postiz.privacy(cfg, "instagram") is None
    yt = postiz._settings("youtube", {"title": "How reverb works"}, None, {}, postiz.privacy(cfg, "youtube"))
    assert yt["type"] == "private"
    tk = postiz._settings("tiktok", {"title": "x"}, None, {}, postiz.privacy(cfg, "tiktok"), {"duet": False})
    assert tk["privacy_level"] == "SELF_ONLY" and tk["duet"] is False and tk["stitch"] is True


def test_package_override_and_bad_values(cfg):
    assert postiz.privacy(cfg, "youtube", {"privacy": {"youtube": "public"}}) == "public"
    with pytest.raises(postiz.PostizError):
        postiz.privacy(cfg, "youtube", {"privacy": {"youtube": "PUBLIC_TO_EVERYONE"}})
    bad = json.loads(json.dumps(cfg))
    bad["publishing"]["privacy"]["tiktok"] = "public"
    with pytest.raises(postiz.PostizError):
        postiz.privacy(bad, "tiktok")


def test_settings_without_privacy_never_fall_back_to_public():
    assert postiz._settings("youtube", {"title": "abc"}, None, {})["type"] == "private"
    assert postiz._settings("tiktok", {"title": "abc"}, None, {})["privacy_level"] == "SELF_ONLY"


# ----------------------------------------------------------------------------- rate
def test_rate_comes_from_config(monkeypatch):
    slept = []
    monkeypatch.setattr(postiz.time, "sleep", lambda s: slept.append(s))
    postiz.CALLS["t"] = []
    for _ in range(3):
        postiz._throttle(lambda *_: None, rate=3)
    assert not slept
    postiz._throttle(lambda *_: None, rate=3)
    assert slept and slept[0] > 3000
    postiz.CALLS["t"] = []


def test_429_waits_for_retry_after_then_tries_once_more(monkeypatch):
    monkeypatch.setenv("POSTIZ_API_KEY", "k")
    monkeypatch.setattr(postiz, "_throttle", lambda *a, **k: None)
    slept, calls = [], []
    monkeypatch.setattr(postiz.time, "sleep", lambda s: slept.append(s))

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake(req, timeout):
        calls.append(req.full_url)
        if len(calls) == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many", {"Retry-After": "120"}, io.BytesIO(b""))
        return Resp(b'{"ok": true}')

    monkeypatch.setattr(postiz.urllib.request, "urlopen", fake)
    assert postiz._req({"base_url": "http://x/api"}, "GET", "/integrations") == {"ok": True}
    assert slept == [120.0] and len(calls) == 2


def test_retry_after_parsing():
    assert postiz._retry_after("30") == 30.0
    assert postiz._retry_after(None) == 900.0
    assert postiz._retry_after("99999") == 3600.0


# ----------------------------------------------------------------------------- horizontal YouTube
def test_youtube_gets_the_horizontal_video_for_horizontal_profiles(cfg):
    pkg = {"platforms": ["youtube_mid"], "video": "a.mp4", "video_horizontal": "a-h.mp4"}
    assert postiz.youtube_variants(cfg, pkg) == [("youtube_h", "video_horizontal")]
    both = {**pkg, "platforms": ["shorts", "youtube_long"]}
    assert postiz.youtube_variants(cfg, both) == [("youtube", "video"), ("youtube_h", "video_horizontal")]
    shorts = {"platforms": ["shorts", "reels"], "video": "a.mp4", "video_horizontal": None}
    assert postiz.youtube_variants(cfg, shorts) == [("youtube", "video")]
    missing = {"platforms": ["youtube_mid"], "video": "a.mp4", "video_horizontal": None}
    assert postiz.youtube_variants(cfg, missing) == [("youtube", "video")]


def test_horizontal_post_uses_youtube_slots(cfg):
    st = {"taken": {}}
    tz = timezone(timedelta(hours=-6))
    when = postiz.next_slot({"slots": {"youtube": ["18:30"]}, "utc_offset": "-06:00"}, "youtube_h", "en", st,
                            now=datetime(2026, 12, 10, 9, 0, tzinfo=tz))
    assert (when.hour, when.minute) == (18, 30)


# ----------------------------------------------------------------------------- thumbnails
def test_thumbnail_prompt_comes_from_the_script(tmp_path):
    tdir = tmp_path / "topics" / "reverb"
    (tdir / "lessons" / "01-intro").mkdir(parents=True)
    (tdir / "lessons" / "01-intro" / "script.en.json").write_text(json.dumps(
        {"packaging": {"thumbnail_prompt": "a cathedral filled with echoing sound waves", "thumbnail_text": "Why rooms ring"}}))
    pf = tdir / "out" / "publish" / "01-intro-en" / "package.json"
    pf.parent.mkdir(parents=True)
    pkg = {"lesson": "01-intro", "language": "en", "title": "How reverb works"}
    got = thumbs.with_script_packaging(pf, pkg)
    assert got["thumbnail_prompt"].startswith("a cathedral")
    assert thumbs._prompt(got, {"style": "S"}, False).startswith("a cathedral filled")
    assert thumbs._title(got) == "Why rooms ring"
    assert thumbs.with_script_packaging(pf, {**pkg, "lesson": "missing"}) == {**pkg, "lesson": "missing"}


def test_core_comfy_workflow_fills_every_marker():
    wf = json.loads((ROOT / "config" / "comfy" / "core_t2i_api.json").read_text(encoding="utf-8"))
    vals = {"prompt": "p", "negative": "n", "width": 1280, "height": 720, "seed": 7,
            "checkpoint": "model.safetensors", "steps": 30, "cfg": 6.0}
    out = comfyui.fill(wf, vals)
    assert "{{" not in json.dumps(out)
    assert out["5"]["inputs"]["width"] == 1280 and isinstance(out["3"]["inputs"]["steps"], int)
    assert out["3"]["inputs"]["seed"] == 7 and out["4"]["inputs"]["ckpt_name"] == "model.safetensors"
    assert {n["class_type"] for n in out.values()} <= {"KSampler", "CheckpointLoaderSimple", "EmptyLatentImage",
                                                        "CLIPTextEncode", "VAEDecode", "SaveImage"}


def test_core_workflow_is_blocked_until_its_checkpoint_licence_is_set(cfg):
    t = thumbs._cfg()
    assert thumbs._licence_ok("comfy-core-t2i", t)[0] is False
    t["workflow_values"] = {"comfy-core-t2i": {"licence": "apache-2.0", "source_url": "https://example.org"}}
    assert thumbs._licence_ok("comfy-core-t2i", t) == (True, "apache-2.0")


# ----------------------------------------------------------------------------- analytics
def test_published_compares_real_instants():
    now = datetime(2026, 12, 11, 1, 0, tzinfo=timezone.utc)      # 19:00 on Dec 10 in Mexico City
    assert analytics.published("2026-12-10T18:30:00-06:00", now)
    assert not analytics.published("2026-12-10T19:30:00-06:00", now)
    assert analytics.published(None, now)


def _db(tmp_path, monkeypatch):
    monkeypatch.setattr(analytics, "DB", tmp_path / "a.sqlite")
    return analytics.db()


def test_totals_follow_the_postiz_aggregation(tmp_path, monkeypatch):
    c = _db(tmp_path, monkeypatch)
    rows = [("p1", "views", "2026-12-0%d" % d, v, "postiz", "t") for d, v in ((1, 10), (2, 20), (3, 30))]
    rows += [("p2", "followers", "2026-12-0%d" % d, v, "postiz", "t") for d, v in ((1, 100), (2, 110))]
    c.executemany("INSERT INTO metrics VALUES (?,?,?,?,?,?)", rows)
    c.execute("INSERT INTO aggregation VALUES ('p2','followers','latest')")
    assert analytics._latest(c, "views")["p1"] == 60                 # growing daily views are summed, not "last"
    assert analytics._latest(c, "followers")["p2"] == 110


def test_youtube_value_wins_even_when_postiz_has_a_later_day(tmp_path, monkeypatch):
    c = _db(tmp_path, monkeypatch)
    c.executemany("INSERT INTO metrics VALUES (?,?,?,?,?,?)", [
        ("p1", "views", "2026-12-05", 500, "youtube", "t"),
        ("p1", "views", "2026-12-06", 40, "postiz", "t")])
    assert analytics._latest(c, "views")["p1"] == 500


def test_old_databases_get_the_new_table(tmp_path, monkeypatch):
    old = sqlite3.connect(tmp_path / "a.sqlite")
    old.execute("CREATE TABLE metrics (post_id TEXT, metric TEXT, day TEXT, value REAL, source TEXT, fetched_at TEXT, "
                "PRIMARY KEY (post_id, metric, day, source))")
    old.commit()
    old.close()
    c = _db(tmp_path, monkeypatch)
    assert c.execute("SELECT count(*) FROM aggregation").fetchone() == (0,)


def test_dry_run_lists_privacy_and_both_youtube_uploads(cfg, tmp_path, monkeypatch):
    d = tmp_path / "topics" / "reverb" / "out" / "publish" / "01-intro-en"
    d.mkdir(parents=True)
    (d / "package.json").write_text(json.dumps({"lesson": "01-intro", "language": "en", "title": "How reverb works",
                                                "status": "approved", "video": "v.mp4", "video_horizontal": "v-h.mp4",
                                                "platforms": ["shorts", "youtube_mid"]}))
    monkeypatch.setattr(postiz, "ROOT", tmp_path)
    monkeypatch.setattr(postiz, "STATE", tmp_path / "state.json")
    monkeypatch.setattr(postiz, "_req", lambda *a, **k: pytest.fail("dry run must not call Postiz"))
    c = json.loads(json.dumps(cfg))
    c["publishing"]["postiz"]["accounts"] = {"youtube": {"en": "yt1"}, "tiktok": {"en": "tk1"}}
    lines = []
    assert postiz.run(c, dry_run=True, log=lines.append) == 0
    text = "\n".join(lines)
    assert "youtube   en" in text and "youtube_h en" in text and "tiktok    en" in text
    assert text.count("private") == 2 and "SELF_ONLY" in text


def _approved_pkg(tmp_path, **extra):
    d = tmp_path / "topics" / "reverb" / "out" / "publish" / "01-intro-en"
    d.mkdir(parents=True, exist_ok=True)
    pkg = {"lesson": "01-intro", "language": "en", "title": "How reverb works", "status": "approved",
           "video": "v.mp4", "video_horizontal": "v-h.mp4", "platforms": ["shorts", "youtube_mid"], **extra}
    (d / "package.json").write_text(json.dumps(pkg))
    (d / "v.mp4").write_bytes(b"v")
    (d / "v-h.mp4").write_bytes(b"h")
    return d


def test_a_package_on_youtube_from_before_gets_no_second_youtube_upload(cfg, tmp_path, monkeypatch):
    """Before the split, every YouTube post was "youtube" with no "platform" field. Adding "youtube_h" now
    would put the same lesson on the channel twice."""
    _approved_pkg(tmp_path, status="scheduled",
                  postiz={"youtube": {"post": "p1", "scheduled_at": "2026-12-01T18:30:00-06:00"}})
    monkeypatch.setattr(postiz, "ROOT", tmp_path)
    c = json.loads(json.dumps(cfg))
    c["publishing"]["postiz"]["accounts"] = {"youtube": {"en": "yt1"}, "tiktok": {"en": "tk1"}}
    assert [i["key"] for i in postiz.plan(c)] == ["tiktok"]

    _approved_pkg(tmp_path, status="scheduled",            # written by the new code: the missing one is added
                  postiz={"youtube": {"post": "p1", "scheduled_at": "x", "platform": "youtube"}})
    assert [i["key"] for i in postiz.plan(c)] == ["youtube_h", "tiktok"]


def test_the_slot_is_picked_after_the_uploads_and_the_rate_wait(cfg, tmp_path, monkeypatch):
    d = _approved_pkg(tmp_path)
    monkeypatch.setattr(postiz, "ROOT", tmp_path)
    monkeypatch.setattr(postiz, "STATE", tmp_path / "state.json")
    tz = timezone(timedelta(hours=-6))
    clock = {"now": datetime(2026, 12, 10, 17, 50, tzinfo=tz)}       # 18:30 is free and 40 min away
    real_next = postiz.next_slot
    monkeypatch.setattr(postiz, "next_slot", lambda *a, **k: real_next(*a, now=clock["now"]))
    sent = []

    def fake_req(pz, method, path, body=None, files=None, log=print):
        if path == "/upload":
            clock["now"] += timedelta(minutes=45)                     # a slow upload plus a rate-limit wait
            return {"id": "m", "path": "/m"}
        sent.append(body() if callable(body) else body)
        return [{"postId": "p"}]

    monkeypatch.setattr(postiz, "_req", fake_req)
    monkeypatch.setattr(postiz, "_throttle", lambda *a, **k: None)
    monkeypatch.setattr(thumbs, "run", lambda **k: None)
    c = json.loads(json.dumps(cfg))
    c["publishing"]["postiz"]["accounts"] = {"youtube": {"en": "yt1"}}
    c["publishing"]["postiz"]["slots"] = {"youtube": ["18:30"]}
    c["publishing"]["postiz"]["utc_offset"] = "-06:00"
    assert postiz.run(c, log=lambda *_: None) == 0
    for body in sent:
        when = datetime.fromisoformat(body["date"].replace("Z", "+00:00"))
        assert when > clock["now"].astimezone(timezone.utc)          # never in the past
    pkg = json.loads((d / "package.json").read_text())
    assert pkg["postiz"]["youtube"]["scheduled_at"].startswith("2026-12-11T18:30")
    assert pkg["postiz"]["youtube"]["platform"] == "youtube"


# ----------------------------------------------------------------------------- never post twice
def _one_youtube(cfg, tmp_path, monkeypatch, fake_req):
    d = _approved_pkg(tmp_path, platforms=["shorts"])
    monkeypatch.setattr(postiz, "ROOT", tmp_path)
    monkeypatch.setattr(postiz, "STATE", tmp_path / "state.json")
    monkeypatch.setattr(postiz, "_req", fake_req)
    monkeypatch.setattr(postiz, "_throttle", lambda *a, **k: None)
    monkeypatch.setattr(thumbs, "run", lambda **k: None)
    c = json.loads(json.dumps(cfg))
    c["publishing"]["postiz"]["accounts"] = {"youtube": {"en": "yt1"}}
    return d, c


def _poster(fail_with=None):
    sent = []

    def fake_req(pz, method, path, body=None, files=None, log=print):
        if path == "/upload":
            return {"id": "m", "path": "/m"}
        sent.append(body() if callable(body) else body)
        if fail_with:
            raise fail_with
        return [{"postId": "p1"}]
    return sent, fake_req


@pytest.mark.parametrize("err", [TimeoutError("timed out"), urllib.error.URLError("connection reset"),
                                 postiz.PostizError("POST /posts: HTTP 502 b''", status=502),
                                 ValueError("reply was not JSON")])
def test_a_post_with_no_clear_answer_is_never_sent_again(cfg, tmp_path, monkeypatch, err):
    sent, fake = _poster(err)
    d, c = _one_youtube(cfg, tmp_path, monkeypatch, fake)
    with pytest.raises(postiz.PostizError, match="clear-pending"):
        postiz.run(c, log=lambda *_: None)
    pkg = json.loads((d / "package.json").read_text())
    assert "youtube" in pkg["postiz_pending"] and pkg["needs_attention"] and "postiz" not in pkg
    lines = []
    assert postiz.run(c, log=lines.append) == 0                  # second run: skipped, nothing sent
    assert len(sent) == 1 and any("clear-pending" in x for x in lines)
    assert postiz.plan(c) == []


def test_clear_pending_lets_it_go_out_once_checked(cfg, tmp_path, monkeypatch):
    sent, fake = _poster(TimeoutError("timed out"))
    d, c = _one_youtube(cfg, tmp_path, monkeypatch, fake)
    with pytest.raises(postiz.PostizError):
        postiz.run(c, log=lambda *_: None)
    assert postiz.clear_pending(log=lambda *_: None) == 0
    assert "postiz_pending" not in json.loads((d / "package.json").read_text())
    sent2, ok = _poster()
    monkeypatch.setattr(postiz, "_req", ok)
    assert postiz.run(c, log=lambda *_: None) == 0
    pkg = json.loads((d / "package.json").read_text())
    assert pkg["postiz"]["youtube"]["post"] == "p1" and "postiz_pending" not in pkg and len(sent2) == 1


def test_a_clear_refusal_leaves_no_marker(cfg, tmp_path, monkeypatch):
    sent, fake = _poster(postiz.PostizError("POST /posts: HTTP 400 b'bad'", status=400))
    d, c = _one_youtube(cfg, tmp_path, monkeypatch, fake)
    with pytest.raises(postiz.PostizError, match="HTTP 400"):
        postiz.run(c, log=lambda *_: None)
    pkg = json.loads((d / "package.json").read_text())
    assert "postiz_pending" not in pkg and [i["key"] for i in postiz.plan(c)] == ["youtube"]


def test_a_stopped_run_keeps_the_marker(cfg, tmp_path, monkeypatch):
    sent, fake = _poster(KeyboardInterrupt())
    d, c = _one_youtube(cfg, tmp_path, monkeypatch, fake)
    with pytest.raises(KeyboardInterrupt):
        postiz.run(c, log=lambda *_: None)
    assert "youtube" in json.loads((d / "package.json").read_text())["postiz_pending"]
    assert not (d / "package.json.tmp").exists()


def test_only_one_publish_run_at_a_time(cfg, tmp_path, monkeypatch):
    from core.proc import FileLock
    sent, fake = _poster()
    d, c = _one_youtube(cfg, tmp_path, monkeypatch, fake)
    other = FileLock(tmp_path / "data" / "publish.lock")
    assert other.acquire()                                      # another vc publish holds it
    try:
        lines = []
        assert postiz.run(c, log=lines.append) == 3
        assert sent == [] and any("another `vc publish`" in x for x in lines)
        assert postiz.run(c, dry_run=True, log=lambda *_: None) == 0   # a preview never waits for the lock
    finally:
        other.release()
    assert postiz.run(c, log=lambda *_: None) == 0 and len(sent) == 1


def test_a_3d_lesson_gets_a_thumbnail_in_the_look_of_its_animations(tmp_path):
    from publish import thumbs
    f = tmp_path / "t" / "out" / "publish" / "l1-es" / "package.json"
    les = tmp_path / "t" / "lessons" / "l1"
    les.mkdir(parents=True)
    pkg, t = {"lesson": "l1", "language": "es"}, {"style": "channel"}
    assert thumbs.look(f, pkg, t)["style"] == "channel"
    (les / "script.es.json").write_text('{"animation_style": "3d"}', encoding="utf-8")
    assert thumbs.look(f, pkg, t)["style"] == thumbs.STYLE_3D


def test_a_vertical_only_lesson_gets_a_tall_thumbnail_and_an_idea_per_variant(tmp_path):
    from publish import thumbs
    f = tmp_path / "t" / "out" / "publish" / "l1-es" / "package.json"
    les = tmp_path / "t" / "lessons" / "l1"
    les.mkdir(parents=True)
    (les / "script.es.json").write_text('{"packaging": {"thumbnail_prompts": ["an ear", "a wave", ""]}}', encoding="utf-8")
    (tmp_path / "t" / "plan.json").write_text(
        '{"lessons": [{"id": "l1", "visuals": {"orientation": "vertical"}}]}', encoding="utf-8")
    pkg, t = {"lesson": "l1", "language": "es"}, {"style": "channel", "size": [1280, 720]}
    got = thumbs.look(f, pkg, t)
    assert got["size"] == [1080, 1920] and got["prompts"] == ["an ear", "a wave"] and t["size"] == [1280, 720]
    assert thumbs.look(f, {**pkg, "video_horizontal": "l1-es-h.mp4"}, t)["size"] == [1280, 720]
