"""Brand kit (core/brand.py): saved once, applied to every video; edited in the GUI (Settings > Brand kit)."""
import base64
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from core import brand
from gui import server

ROOT = Path(__file__).resolve().parents[1]
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg==")


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "video creator"                       # a space, as on the owner's PC
    (r / "library" / "brand").mkdir(parents=True)
    (r / "config" / "brand").mkdir(parents=True)
    return r


def test_an_untouched_kit_changes_nothing(root):
    kit = brand.load(root / "config" / "brand" / "brand.json")
    assert kit == brand.DEFAULT and brand.check(kit, root) == []
    assert brand.scene_look(kit) is None and brand.finish_params(kit, root) is None
    scene = (ROOT / "pipeline" / "visuals" / "lesson_scene.py").read_text(encoding="utf-8")
    assert '"#0F1726", "#F4F1EA", "#9AA6B8"' in scene and '"amber": "#FF9F1C"' in scene   # the same defaults


def test_save_checks_and_keeps_the_old_kit(root):
    f, kept = root / "config" / "brand" / "brand.json", root / ".zwork" / "brand-kept"
    brand.save({"name": "A", "colours": {"accent": "#112233"}}, f, kept, root)
    brand.save({"name": "B"}, f, kept, root)
    assert brand.load(f)["name"] == "B" and len(list(kept.glob("brand-*.json"))) == 1
    with pytest.raises(ValueError, match="not #RRGGBB"):
        brand.save({"colours": {"accent": "orange"}}, f, kept, root)
    with pytest.raises(ValueError, match="no logo"):
        brand.save({"watermark": {"enabled": True}}, f, kept, root)
    with pytest.raises(ValueError, match="intro is on"):
        brand.save({"intro": {"enabled": True, "file": "library/brand/intro.mp4"}}, f, kept, root)


@pytest.mark.parametrize("rel", ["../secret.png", "C:/Windows/x.png", "/etc/x.png", "topics/a/logo.png",
                                 "library/brand/../../x.png", ""])
def test_kit_files_only_come_from_the_brand_folders(root, rel):
    (root / "topics" / "a").mkdir(parents=True)
    (root / "topics" / "a" / "logo.png").write_bytes(PNG)
    assert brand.rel_ok(rel, root) is None


def test_scene_look_and_finish_params(root):
    (root / "library" / "brand" / "logo.png").write_bytes(PNG)
    kit = brand._merge(brand.DEFAULT, {"colours": {"accent": "#00AAFF"}, "fonts": {"title": {"family": "Inter"}},
                                       "logo": "library/brand/logo.png", "watermark": {"enabled": True}})
    look = brand.scene_look(kit)
    assert look["accent"] == "#00AAFF" and look["fonts"] == {"title": "Inter", "captions": ""}
    fp = brand.finish_params(kit, root)
    assert set(fp) == {"watermark"} and len(fp["watermark"]["logo"]) == 16           # the logo's hash: a new logo rebuilds
    (root / "library" / "brand" / "logo.png").write_bytes(PNG + b"x")
    assert brand.finish_params(kit, root)["watermark"]["logo"] != fp["watermark"]["logo"]


def test_watermark_stays_in_the_safe_area():
    x, y = brand.watermark_xy("top-right", 1080, 1920, 150)
    assert x.startswith("W-w-") and int(y) >= 1920 * 0.08                            # below the top 8 %
    x, y = brand.watermark_xy("bottom-left", 1080, 1920, 150)
    assert y == f"H-h-{int(1920 * 0.25)}"                                             # above the bottom 25 %
    assert brand.watermark_xy("top-left", 1920, 1080, 150)[1] == str(int(1920 * 0.035))


def _kit(root, **over):
    for n in ("logo.png", "intro.mp4", "outro.mp4"):
        (root / "library" / "brand" / n).write_bytes(PNG)
    return brand._merge(brand.DEFAULT, {"logo": "library/brand/logo.png", **over})


def test_the_ffmpeg_command(root):
    info = {"w": 1080, "h": 1920, "fps": 30.0, "audio": True, "seconds": 20.0}
    v = ["-c:v", "libx264"]
    kit = _kit(root, watermark={"enabled": True, "corner": "top-left", "opacity": 0.5, "size": 0.1})
    cmd = brand.apply_command("ffmpeg", Path("in.mp4"), Path("out.mp4"), kit, info, {}, v, root)
    fc = cmd[cmd.index("-filter_complex") + 1]
    assert "colorchannelmixer=aa=0.50" in fc and "scale=108:-1" in fc and "concat" not in fc and "-c:a" in cmd
    kit = _kit(root, intro={"enabled": True, "file": "library/brand/intro.mp4"},
               outro={"enabled": True, "file": "library/brand/outro.mp4"})
    parts = {"intro": {"audio": False, "seconds": 2.0}, "outro": {"audio": True, "seconds": 3.0}}
    cmd = brand.apply_command("ffmpeg", Path("in.mp4"), Path("out.mp4"), kit, info, parts, v, root)
    fc = cmd[cmd.index("-filter_complex") + 1]
    assert "concat=n=3:v=1:a=1" in fc and "anullsrc=r=48000:cl=stereo,atrim=duration=2.000" in fc
    assert "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920" in fc and "color=#0F1726" in fc
    assert cmd[cmd.index("-c:a") + 1] == "aac"
    assert brand.apply_command("ffmpeg", Path("a"), Path("b"), brand.DEFAULT, info, {}, v, root) is None


def test_deliver_applies_the_kit_and_rebuilds_when_it_changes():
    src = (ROOT / "pipeline" / "core" / "build.py").read_text(encoding="utf-8")
    deliver = src[src.index("class Deliver"):src.index("class Qa")]
    assert "brand.finish_params(brand.load())" in deliver and "brand.apply(" in deliver
    assert "finish(hz," in deliver                                                   # the horizontal copy too
    vis = src[src.index("class Visuals"):src.index("def prepare_assets")]
    assert 'params["brand"] = look' in vis and 'env["VC_BRAND"]' in vis
    scene = (ROOT / "pipeline" / "visuals" / "lesson_scene.py").read_text(encoding="utf-8")
    assert 'os.environ["VC_BRAND"]' in scene and "font=CAPTION_FONT" in scene


# ----------------------------------------------------------------------------- GUI
def test_gui_saves_the_kit_and_files(root):
    st = server.brand_state(root)
    assert st["kit"]["name"] == "Sinwave" and st["files"]["logo"] == {"path": "", "exists": False}
    up = server.brand_file({"kind": "logo", "name": "My Logo.PNG", "data": "data:image/png;base64,"
                            + base64.b64encode(PNG).decode()}, root)
    assert up["path"] == "library/brand/logo.png"
    server.brand_file({"kind": "logo", "name": "v2.png", "data": base64.b64encode(PNG).decode()}, root)
    assert len(list((root / ".zwork" / "brand-kept").glob("*logo.png"))) == 1         # the old logo set aside
    kit = st["kit"]
    kit.update(logo=up["path"], watermark={**kit["watermark"], "enabled": True}, name="  Sinwave  ")
    out = server.save_brand({"kit": kit}, root)
    assert out["ok"] and out["kit"]["watermark"]["enabled"] and out["files"]["logo"]["exists"]
    assert json.loads((root / "config" / "brand" / "brand.json").read_text())["name"] == "Sinwave"


@pytest.mark.parametrize("body, why", [
    ({"kind": "script", "name": "a.png", "data": "AA=="}, "unknown brand file"),
    ({"kind": "logo", "name": "a.exe", "data": "AA=="}, "use .png"),
    ({"kind": "intro", "name": "a.png", "data": "AA=="}, "use .mp4"),
    ({"kind": "logo", "name": "a.png", "data": ""}, "empty"),
])
def test_gui_refuses_odd_uploads(root, body, why):
    with pytest.raises(ValueError, match=why):
        server.brand_file(body, root)


def test_gui_routes_and_card():
    src = (ROOT / "pipeline" / "gui" / "server.py").read_text(encoding="utf-8")
    post = src[src.index("def do_POST"):]
    assert '"/api/brand"' in post and '"/api/brand_file"' in post
    page = (ROOT / "pipeline" / "gui" / "static" / "index.html").read_text(encoding="utf-8")
    assert 'id="brandCard"' in page and "/api/brand_file" in page and 'data-brfile="logo"' in page


@pytest.mark.gpu                                                    # needs FFmpeg (not in the fast suite)
def test_apply_for_real(root, tmp_path):
    ff = shutil.which("ffmpeg")
    if not ff:
        pytest.skip("no ffmpeg")
    lib = root / "library" / "brand"
    subprocess.run([ff, "-y", "-v", "error", "-f", "lavfi", "-i", "color=red:s=64x64", "-frames:v", "1",
                    str(lib / "logo.png")], check=True)
    subprocess.run([ff, "-y", "-v", "error", "-f", "lavfi", "-i", "color=blue:s=320x180:r=30:d=1",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(lib / "intro.mp4")], check=True)
    src = tmp_path / "master.mp4"
    subprocess.run([ff, "-y", "-v", "error", "-f", "lavfi", "-i", "color=green:s=360x640:r=30:d=2", "-f", "lavfi",
                    "-i", "sine=f=440:d=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
                    str(src)], check=True)
    kit = brand._merge(brand.DEFAULT, {"logo": "library/brand/logo.png", "watermark": {"enabled": True},
                                       "intro": {"enabled": True, "file": "library/brand/intro.mp4"}})
    out = tmp_path / "out dir" / "lesson-en.mp4"
    assert brand.apply(ff, src, out, kit, ["-c:v", "libx264", "-pix_fmt", "yuv420p"], log=lambda *_: None, root=root)
    from core import audio
    assert 2.8 < audio.probe_seconds(ff, out) < 3.3                                  # 1 s intro + 2 s video
