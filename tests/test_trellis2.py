"""TRELLIS.2 image -> GLB (engines/trellis2.py). The API graph is checked against the node signatures ComfyUI
0.48.2 reported (tests/fixtures/comfy_trellis2_nodes.json, from /object_info); the real run is @gpu."""
import json
from pathlib import Path

import pytest

from engines import trellis2 as t2
from licence import _denied_by_class

ROOT = Path(__file__).resolve().parents[1]
NODES = json.loads((ROOT / "tests" / "fixtures" / "comfy_trellis2_nodes.json").read_text(encoding="utf-8"))["nodes"]


def links_ok(wf):
    """Every input that is a link points at an existing node and an output slot it has, with a matching type."""
    for nid, n in wf.items():
        sig = NODES[n["class_type"]]
        for name, v in n["inputs"].items():
            assert name in sig["required"] or name in sig["optional"], (n["class_type"], name)
            if isinstance(v, list):
                src = wf[v[0]]
                out_type = NODES[src["class_type"]]["output"][v[1]]
                want = (sig["required"].get(name) or sig["optional"].get(name))
                assert out_type in want.split(","), (n["class_type"], name, out_type, want)
        for name in sig["required"]:
            assert name in n["inputs"], f"{n['class_type']} misses {name}"


@pytest.mark.parametrize("res", t2.RESOLUTIONS)
@pytest.mark.parametrize("texture", t2.TEXTURES)
def test_every_graph_matches_comfyui_s_node_signatures(res, texture):
    wf = t2.workflow("in.png", res, texture)
    links_ok(wf)
    types = [n["class_type"] for n in wf.values()]
    assert types.count("SaveGLB") == 1 and types.count("KSampler") == (4 if res > 512 else 3)
    assert ("Trellis2UpsampleStage" in types) == (res > 512)
    assert ("PaintMesh" in types) == (texture == "vertex") and ("BakeTextureFromVoxel" in types) == (texture == "baked")


def test_only_the_eu_safe_trellis2_weights_are_loaded():
    wf = t2.workflow("in.png")
    names = {v for n in wf.values() for v in n["inputs"].values() if isinstance(v, str) and v.endswith(".safetensors")}
    assert names == set(t2.WEIGHTS.values())
    assert not any("pixal3d" in n or "hunyuan" in n for n in names)
    assert _denied_by_class("pixal3d-custom") and _denied_by_class("tencent-hunyuan-community")
    assert not _denied_by_class(t2.LICENCE["licence"])


def test_sampler_settings_follow_the_template():
    wf = t2.workflow("in.png", 1536, seed=7)
    ks = [n["inputs"] for n in wf.values() if n["class_type"] == "KSampler"]
    assert [(k["steps"], k["cfg"]) for k in ks] == [(12, 7.5), (20, 7.5), (12, 7.5), (12, 1.0)]
    up = next(n for n in wf.values() if n["class_type"] == "Trellis2UpsampleStage")
    assert up["inputs"]["target_resolution"] == 1536
    with pytest.raises(ValueError):
        t2.workflow("in.png", 768)


def test_missing_weights_are_listed(tmp_path):
    assert len(t2.missing_weights(tmp_path)) == 5
    for k, f in t2.WEIGHTS.items():
        (tmp_path / t2.WEIGHT_DIRS[k]).mkdir(exist_ok=True)
        (tmp_path / t2.WEIGHT_DIRS[k] / f).write_bytes(b"x")
    assert t2.missing_weights(tmp_path) == []


def test_glb_outputs_are_found_whatever_key_comfyui_uses():
    entry = {"outputs": {"9": {"3d": [{"filename": "m_00001_.glb", "subfolder": "vc_trellis2", "type": "output"}]},
                         "4": {"images": [{"filename": "p.png"}]}, "5": {"text": ["x"]}}}
    assert [f["filename"] for f in t2.output_files(entry)] == ["m_00001_.glb"]


def test_a_cached_model_is_returned_without_comfyui(tmp_path, monkeypatch):
    import hashlib
    img = tmp_path / "in.png"
    img.write_bytes(b"png")
    h = hashlib.sha256(img.read_bytes() + json.dumps({"resolution": 512, "texture": "vertex", "seed": 42},
                                                     sort_keys=True).encode()).hexdigest()[:16]
    folder = tmp_path / "lib" / "models" / "trellis2" / h
    folder.mkdir(parents=True)
    (folder / "model.glb").write_bytes(b"glTF")
    (folder / "run.json").write_text(json.dumps({"seconds": 80, "peak_vram_mib": 7000}), encoding="utf-8")
    from engines import comfyui
    monkeypatch.setattr(comfyui, "alive", lambda base: pytest.fail("ComfyUI must not be called"))
    run = t2.generate("http://x", img, tmp_path / "lib")
    assert run["cached"] and run["glb"].endswith("model.glb")


def test_vc_trellis_prints_the_workflow_on_a_dry_run(capsys):
    import vc
    assert vc.main(["trellis", "x.png", "--res", "1024", "--texture", "baked", "--dry-run"]) == 0
    wf = json.loads(capsys.readouterr().out)
    assert any(n["class_type"] == "Trellis2UpsampleStage" for n in wf.values())


@pytest.mark.gpu
def test_trellis2_really_makes_a_glb_on_this_pc(tmp_path):
    """Needs ComfyUI running (--lowvram) with the weights; the RTX 3070 8 GB report lives in run.json."""
    from engines import comfyui
    if not comfyui.alive("http://127.0.0.1:8188"):
        pytest.skip("ComfyUI is not running")
    from PIL import Image, ImageDraw
    img = tmp_path / "ball.png"
    im = Image.new("RGB", (512, 512), "white")
    ImageDraw.Draw(im).ellipse((96, 96, 416, 416), fill=(200, 60, 60))
    im.save(img)
    run = t2.generate("http://127.0.0.1:8188", img, tmp_path / "lib", 512, "vertex")
    assert Path(run["glb"]).read_bytes()[:4] == b"glTF"
