"""Illustration beats and `vc image`: pictures of ideas drawn through the local ComfyUI (engines/comfy_images.py).
ComfyUI is faked here; a real run needs a running ComfyUI with an exported image workflow."""
import json
import types
from pathlib import Path

from core import build
from engines import comfy_images, comfyui
from visuals import beats

WF = {"3": {"class_type": "KSampler", "inputs": {"seed": 1, "steps": "{{steps}}", "cfg": 6.0}},
      "6": {"class_type": "CLIPTextEncode", "inputs": {"text": "{{prompt}}"}},
      "7": {"class_type": "CLIPTextEncode", "inputs": {"text": "{{negative}}"}},
      "5": {"class_type": "EmptyLatentImage", "inputs": {"width": "{{width}}", "height": "{{height}}"}},
      "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "x"}}}


def _cfg(tmp_path, engine="comfy-core-t2i", licence="apache-2.0", **images):
    wf = tmp_path / "comfy flows" / "t2i_api.json"
    wf.parent.mkdir(parents=True, exist_ok=True)
    wf.write_text(json.dumps(WF), encoding="utf-8")
    return {"engines": {"thumbnails": {"engine": "ming-image-0.2", "comfyui_url": "http://127.0.0.1:8188",
                                       "workflows": {engine: str(wf)},
                                       "workflow_values": {engine: {"steps": 20, "licence": licence,
                                                                    "source_url": "https://example.org/model"}}},
                        "images": {"engine": engine, "size": [1000, 600], **images}}}


class FakeComfy:
    def __init__(self, monkeypatch, alive=True):
        self.graphs, self.extra = [], []
        monkeypatch.setattr(comfyui, "alive", lambda base: alive)
        monkeypatch.setattr(comfyui, "run", self.run)

    def run(self, base, graph, out_dir, prefix, timeout_s=900, extra_data=None):
        self.graphs.append(graph)
        self.extra.append(extra_data)
        out_dir.mkdir(parents=True, exist_ok=True)
        p = out_dir / f"{prefix}1.png"
        p.write_bytes(b"\x89PNG fake")
        return [p]


def test_a_picture_is_drawn_once_with_the_channel_style_and_a_licence_sidecar(tmp_path, monkeypatch):
    fake = FakeComfy(monkeypatch)
    lib, locks, notes = tmp_path / "lib", [], []

    class Lock:
        def __enter__(self):
            locks.append("in")

        def __exit__(self, *a):
            locks.append("out")
    got = comfy_images.generate(_cfg(tmp_path), "a sound wave   turning into {{stairs}}", lib, Lock, notes.append)
    out = Path(got["path"])
    assert out.parent == lib / "images" / "generated" and out.read_bytes() == b"\x89PNG fake"
    g = fake.graphs[0]
    assert g["6"]["inputs"]["text"].startswith("a sound wave turning into (stairs). clean flat")
    assert "watermark" in g["7"]["inputs"]["text"] and g["3"]["inputs"]["steps"] == 20
    assert (g["5"]["inputs"]["width"], g["5"]["inputs"]["height"]) == (1008, 608)        # multiples of 16
    rec = json.loads(Path(str(out) + ".licence.json").read_text(encoding="utf-8"))
    assert rec["licence"] == "apache-2.0" and rec["ai_generated"] and rec["engine"] == "comfy-core-t2i"
    assert got["record"] == rec and locks == ["in", "out"]
    again = comfy_images.generate(_cfg(tmp_path), "a sound wave turning into {{stairs}}", lib, Lock, notes.append)
    assert again == got and len(fake.graphs) == 1                       # cached: not drawn again
    other = comfy_images.generate(_cfg(tmp_path), "a filter as a sieve", lib, None, notes.append)
    assert other["path"] != got["path"] and len(fake.graphs) == 2


def test_the_seed_follows_the_prompt_so_a_rebuild_draws_the_same_picture(tmp_path):
    s = comfy_images.settings(_cfg(tmp_path))
    assert comfy_images.values(s, "a")["seed"] == comfy_images.values(s, "a")["seed"] != comfy_images.values(s, "b")["seed"]


def test_nothing_is_drawn_without_an_allowed_licence_comfyui_or_a_workflow(tmp_path, monkeypatch):
    lib, notes = tmp_path / "lib", []
    FakeComfy(monkeypatch)
    assert comfy_images.generate(_cfg(tmp_path, licence="unknown"), "x", lib, log=notes.append) is None
    assert comfy_images.generate(_cfg(tmp_path, licence="cc-by-nc-4.0"), "x", lib, log=notes.append) is None
    assert comfy_images.generate(_cfg(tmp_path, enabled=False), "x", lib, log=notes.append) is None
    cfg = _cfg(tmp_path)
    cfg["engines"]["thumbnails"]["workflows"]["comfy-core-t2i"] = str(tmp_path / "missing.json")
    assert comfy_images.generate(cfg, "x", lib, log=notes.append) is None
    FakeComfy(monkeypatch, alive=False)
    assert comfy_images.generate(_cfg(tmp_path), "x", lib, log=notes.append) is None
    assert comfy_images.generate(_cfg(tmp_path), "   ", lib, log=notes.append) is None
    assert sum("licence gate" in n for n in notes) == 2 and any("not running" in n for n in notes)
    assert any("no workflow" in n for n in notes) and any("enabled is false" in n for n in notes)
    assert not (lib / "images" / "generated").exists()


def test_the_engine_defaults_to_the_thumbnails_one():
    s = comfy_images.settings({"engines": {"thumbnails": {"engine": "ming-image-0.2"}}})
    assert s["engine"] == "ming-image-0.2" and s["size"] == [1024, 1024] and s["enabled"]


def test_the_illustration_beat_is_checked_and_documented():
    seg = lambda b: [{"id": "s01", "narration": "n", "visual": b}]       # noqa: E731
    assert beats.check(seg({"type": "illustration", "prompt": "a filter as a sieve", "label": "Filter"})) == []
    assert "s01: illustration needs prompt" in beats.check(seg({"type": "illustration"}))
    assert any("longer than 400" in e for e in beats.check(seg({"type": "illustration", "prompt": "x" * 401})))
    assert any("prompt that says" in e for e in beats.check(seg({"type": "illustration", "prompt": " "})))
    assert '{"type":"illustration","prompt"' in beats.DSL_DOC
    assert any(o["properties"]["type"]["enum"] == ["illustration"] and o["required"] == ["type", "prompt"]
               for o in beats.beat_schema()["anyOf"])
    fixed = seg({"type": "drawing", "prompt": "p"})
    beats.repair(fixed)
    assert fixed[0]["visual"]["type"] == "illustration"


def test_the_script_asks_for_each_prompt_once():
    script = {"segments": [{"visual": {"type": "illustration", "prompt": "a  sieve"}},
                           {"visual": {"type": "illustration", "prompt": "a sieve"}},
                           {"visual": {"type": "image", "query": "Moog"}}, {"visual": None}]}
    assert comfy_images.wanted(script) == ["a sieve"]


def test_the_visuals_stage_puts_drawn_pictures_in_the_scene_manifest(tmp_path, monkeypatch):
    d = tmp_path / "video creator" / "01-x"
    d.mkdir(parents=True)
    (d / "script.en.json").write_text(json.dumps({"segments": [
        {"id": "s01", "narration": "n", "visual": {"type": "illustration", "prompt": "a filter as a sieve"}}]}),
        encoding="utf-8")
    L = build.Lesson("01-x", d, {})
    calls = []

    def fake(cfg, prompt, lib, lock, log):
        calls.append(prompt)
        return {"path": str(tmp_path / "p.png"), "record": {"path": "p.png", "licence": "MIT", "engine": "ming"}}
    monkeypatch.setattr(comfy_images, "generate", fake)
    man = build.prepare_assets(build.Ctx({}, Path("."), {}, ["en"]), L, "en", lambda m: None)
    assert calls == ["a filter as a sieve"]
    assert man["illustrations"] == {"a filter as a sieve": {"path": str(tmp_path / "p.png"), "credit": ""}}
    assert {"path": "p.png", "licence": "MIT", "engine": "ming"} in man["records"]


def test_the_scene_looks_illustrations_up_by_their_cleaned_prompt():
    src = (Path(__file__).resolve().parents[1] / "pipeline" / "visuals" / "lesson_scene.py").read_text(encoding="utf-8")
    assert "def b_illustration(" in src and 'ASSETS.get("illustrations", {}).get(clean(b.get("prompt")))' in src


def test_vc_image_dry_run_shows_the_engine_and_draws_nothing(tmp_path, monkeypatch, capsys):
    import vc
    monkeypatch.setattr(vc.config, "load", lambda: _cfg(tmp_path))
    assert vc.cmd_image(types.SimpleNamespace(prompt="a sieve", engine=None, dry_run=True)) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["engine"] == "comfy-core-t2i" and out["licence"]["licence"] == "apache-2.0"
    assert out["values"]["prompt"].startswith("a sieve. ")


# ----------------------------------------------------------------------------- Ideogram 4.6 (paid partner node)
REPO_WF = Path(__file__).parents[1] / "config" / "comfy" / "ideogram46_api.json"


def _ideo(tmp_path, monkeypatch, key="sk-test-not-real", **images):
    monkeypatch.setattr(comfy_images, "PAID", {"bought": 0})
    if key is None:
        monkeypatch.delenv("VC_TEST_COMFY_KEY", raising=False)
    else:
        monkeypatch.setenv("VC_TEST_COMFY_KEY", key)
    return {"engines": {"thumbnails": {"comfyui_url": "http://127.0.0.1:8188"},
                        "images": {"engine": "ideogram-4.6", "workflows": {"ideogram-4.6": str(REPO_WF)},
                                   "api_key_env": "VC_TEST_COMFY_KEY", "size": [1080, 1920], **images}}}


def test_ideogram_graph_gets_its_own_inputs_and_the_key_only_in_extra_data(tmp_path, monkeypatch):
    fake = FakeComfy(monkeypatch)
    locks = []
    got = comfy_images.generate(_ideo(tmp_path, monkeypatch), "a compressor squeezing a loud wave", tmp_path / "lib",
                                lock=lambda: locks.append(1) or __import__("contextlib").nullcontext(),
                                log=lambda *_: None)
    node = fake.graphs[0]["1"]["inputs"]
    assert fake.graphs[0]["1"]["class_type"] == "IdeogramTextToImageApi" and node["model"] == "ideogram-4.6"
    assert node["model.size"] == "(1K) 800x1280 (5:8)" and node["model.quality"] == "low"      # nearest to 9:16
    assert node["model.magic_prompt"] == "off" and isinstance(node["model.seed"], int) and node["model.seed"] < 2**31
    assert "No text" in node["model.prompt"] and "{{" not in json.dumps(fake.graphs[0])
    assert fake.extra == [{"api_key_comfy_org": "sk-test-not-real"}]
    assert "sk-test" not in json.dumps(fake.graphs[0]) and locks == []           # runs in the cloud: no GPU lock
    rec = got["record"]
    assert rec["licence"] == "ideogram-tos-output-owned" and rec["paid"] and rec["ai_generated"]
    assert "sk-test" not in json.dumps(rec)


def test_ideogram_without_a_key_buys_nothing(tmp_path, monkeypatch):
    fake = FakeComfy(monkeypatch)
    notes = []
    assert comfy_images.generate(_ideo(tmp_path, monkeypatch, key=None), "a gate", tmp_path / "lib", log=notes.append) is None
    assert fake.graphs == [] and "VC_TEST_COMFY_KEY" in notes[0]


def test_paid_pictures_stop_at_the_cap_and_cached_ones_are_free(tmp_path, monkeypatch):
    fake = FakeComfy(monkeypatch)
    cfg, lib, notes = _ideo(tmp_path, monkeypatch, max_paid_per_run=2), tmp_path / "lib", []
    for p in ("one", "two", "three"):
        comfy_images.generate(cfg, f"picture {p}", lib, log=notes.append)
    assert len(fake.graphs) == 2 and any("max_paid_per_run" in n for n in notes)
    assert comfy_images.generate(cfg, "picture one", lib, log=notes.append) is not None    # cached: no new call
    assert len(fake.graphs) == 2


def test_ideogram_sizes_match_the_node():
    assert comfy_images.ideogram_size(1024, 1024) == "(1K) 1024x1024 (1:1)"
    assert comfy_images.ideogram_size(1920, 1080) == "(1K) 1280x800 (8:5)"
    assert comfy_images.ideogram_size(1000, 1500) == "(1K) 832x1248 (2:3)"
    wf = json.loads(REPO_WF.read_text(encoding="utf-8"))
    assert wf["1"]["inputs"]["model.size"] == "{{size}}" and wf["2"]["class_type"] == "SaveImage"


def test_the_key_is_sent_as_extra_data_to_comfyui(monkeypatch, tmp_path):
    sent = []

    def http(base, path, body=None, timeout=30):
        if path == "/prompt":
            sent.append(body)
            return {"prompt_id": "p1"}
        if path.startswith("/history"):
            return {"p1": {"status": {"completed": True}, "outputs": {"2": {"images": [{"filename": "a.png"}]}}}}
        return b"png"

    monkeypatch.setattr(comfyui, "_http", http)
    comfyui.run("http://x", {"1": {}}, tmp_path, "i_", extra_data={"api_key_comfy_org": "k"})
    comfyui.run("http://x", {"1": {}}, tmp_path, "i_")
    assert sent[0]["extra_data"] == {"api_key_comfy_org": "k"} and "extra_data" not in sent[1]
