"""2026-12-21: old lessons rendered as text because no style was recorded and missing pictures were not counted.
Also: Ideogram thumbnails (paid, capped) and our own Sand3D objects in Blender scenes. No GPU, network or key."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))

from brain import writer  # noqa: E402
from core import config  # noqa: E402
from engines import blender_shot, comfy_images, comfyui  # noqa: E402
from publish import thumbs  # noqa: E402
from visuals import styles, visual_report  # noqa: E402

CFG = config.load()


def test_a_script_with_no_recorded_style_is_checked_against_the_default():
    script = {"segments": [{"id": f"s{i:02d}", "visual": {"type": "plot", "expr": "sin(x)"}} for i in range(1, 9)]}
    assert visual_report.style_of(CFG, script)["id"] == styles.default_id(CFG)
    assert visual_report.before_render(CFG, script)


def test_a_missing_picture_is_recorded_as_a_fallback():
    src = (Path(__file__).parents[1] / "pipeline/visuals/lesson_scene.py").read_text(encoding="utf-8")
    body = re.search(r"def b_image\(.*?\n    def ", src, re.S).group(0)
    assert body.index("note_fallback(self.seg_now") < body.index("self.b_statement(")


def _pkg(tmp_path, name):
    from PIL import Image
    d = tmp_path / name
    d.mkdir()
    Image.new("RGB", (90, 160)).save(d / "cover.png")
    f = d / "package.json"
    f.write_text(json.dumps({"title": "Air wiggles", "thumbnail_prompt": "air", "thumbnail_text": "It wiggles"}), encoding="utf-8")
    return f


def test_ideogram_thumbnails_stay_inside_the_cap_and_keep_the_key_out_of_files(tmp_path, monkeypatch):
    from PIL import Image
    calls = []

    def run(base, graph, out, prefix, timeout_s=900, extra_data=None):
        calls.append((graph["1"]["inputs"], extra_data))
        out.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (1280, 800)).save(out / f"{prefix}1.png")
        return [out / f"{prefix}1.png"]
    monkeypatch.setattr(comfyui, "alive", lambda base: True)
    monkeypatch.setattr(comfyui, "run", run)
    monkeypatch.setattr(comfy_images, "PAID", {"bought": 0})
    monkeypatch.setenv("VC_TEST_COMFY_KEY", "not-a-real-key")
    t = {**thumbs._cfg(), "engine": "ideogram-4.6", "variants": 3, "max_paid_per_run": 3, "api_key_env": "VC_TEST_COMFY_KEY"}
    one, two, notes = _pkg(tmp_path, "one"), _pkg(tmp_path, "two"), []
    assert len(thumbs.make(one, t, log=notes.append)) == 3
    ins, extra = calls[0]
    assert ins["model.size"] == "(1K) 1280x800 (8:5)" and "It wiggles" in ins["model.prompt"] and "{{" not in str(ins)
    assert extra == {"api_key_comfy_org": "not-a-real-key"} and "not-a-real-key" not in one.read_text(encoding="utf-8")
    assert thumbs.make(two, t, log=notes.append) == [] and len(calls) == 3        # cap reached: left for the next run
    assert "thumbnails" not in json.loads(two.read_text(encoding="utf-8")) and "next run" in notes[-1]
    monkeypatch.delenv("VC_TEST_COMFY_KEY")
    assert len(thumbs.make(two, t, log=notes.append)) == 1 and len(calls) == 3    # no key: cover frame, nothing bought
    assert any("VC_TEST_COMFY_KEY" in n for n in notes)


def test_our_own_object_is_used_only_when_named_and_verified(tmp_path):
    d = tmp_path / "dynamic_mic"
    (d / "out" / "verify").mkdir(parents=True)
    (d / "refsheet.json").write_text(json.dumps({"title": "Handheld dynamic vocal microphone (generic)"}), encoding="utf-8")
    (d / "out" / "dynamic_mic.glb").write_bytes(b"glTF")
    rep = d / "out" / "verify" / "report.json"
    rep.write_text('{"pass": false}', encoding="utf-8")
    assert blender_shot.find_object("dynamic microphone", tmp_path) is None
    rep.write_text('{"pass": true}', encoding="utf-8")
    for words in ("dynamic microphone", "a black vocal mic"):
        assert blender_shot.find_object(words, tmp_path)["id"] == "dynamic_mic"
    for words in ("condenser microphone", "dynamic range", "vintage car", ""):
        assert blender_shot.find_object(words, tmp_path) is None


def test_a_broken_promise_reaches_the_revision():
    assert writer.review_fixes({"claims": [], "promise": ["s09: question never answered; fix: say it"]}) == [
        "promise: s09: question never answered; fix: say it"]


def test_the_local_ideogram_is_the_default_free_and_fills_its_workflow():
    t = thumbs._cfg()
    assert t["engine"] == comfy_images.settings(CFG)["engine"] == "ideogram-4.6-local"
    assert not comfy_images.paid({"engine": t["engine"]}) and comfyui.licence_ok(t["engine"], t)[0]
    wf = json.loads((config.ROOT / t["workflows"][t["engine"]]).read_text(encoding="utf-8"))
    g = comfyui.fill(wf, {"prompt": "air", "width": 1280, "height": 720, "seed": 5})
    assert "{{" not in json.dumps(g) and g["17"]["inputs"]["width"] == 1280 and g["11"]["inputs"]["noise_seed"] == 5
    assert all(v[0] in g for n in g.values() for v in n["inputs"].values() if isinstance(v, list))


def test_a_local_picture_gives_the_gpu_back(tmp_path, monkeypatch):
    calls = []

    def http(base, path, body=None, timeout=30):
        calls.append(path)
        if path == "/prompt":
            return {"prompt_id": "p"}
        if path.startswith("/history"):
            return {"p": {"status": {"completed": True}, "outputs": {"2": {"images": [{"filename": "a.png"}]}}}}
        if path == "/free":
            raise comfyui.ComfyError("gone")             # must not lose the finished picture
        return b"png"

    monkeypatch.setattr(comfyui, "_http", http)
    assert comfyui.run("http://x", {}, tmp_path, "i_") and calls[-1] == "/free"
    comfyui.run("http://x", {}, tmp_path, "i_", extra_data={"api_key_comfy_org": "k"})
    assert calls.count("/free") == 1                     # paid pictures load nothing here
