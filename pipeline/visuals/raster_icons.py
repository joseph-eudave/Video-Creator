"""SVG icons -> transparent PNGs with Manim's Cairo camera (run by the visuals stage with the render Python).

Manim 0.22's OpenGL renderer fills SVG paths with holes wrongly (a wallet loses its inside, a bank gains a grey
triangle) and cannot animate SVG mobjects at all, so the scene shows icons as images instead. Cairo draws them
correctly. OpenGL images also ignore transparency (an icon gets a black square), so with "bg" the icon is
flattened onto the stage colour; icons only ever sit on the plain stage.
Usage: python raster_icons.py jobs.json   with jobs = [{"svg": ..., "png": ..., "colour": "#hex"|null, "bg": "#hex"|null}]
"""

import json
import sys
from pathlib import Path


def raster(svg: str, png: str, px: int = 512, colour: str | None = None, bg: str | None = None) -> None:
    from manim import SVGMobject
    from manim.camera.camera import Camera
    from PIL import Image
    m = SVGMobject(svg)
    if colour:
        m.set_color(colour)
    if m.height >= m.width:
        m.scale_to_fit_height(3.7)
    else:
        m.scale_to_fit_width(3.7)
    m.move_to([0, 0, 0])
    cam = Camera(pixel_width=px, pixel_height=px, frame_width=4, frame_height=4, background_opacity=0)
    cam.capture_mobject(m)
    Path(png).parent.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray(cam.pixel_array, "RGBA")
    if bg:
        flat = Image.new("RGBA", im.size, bg)
        flat.alpha_composite(im)
        im = flat.convert("RGB")
    im.save(png)


def main() -> int:
    jobs = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    bad = 0
    for j in jobs:
        try:
            raster(j["svg"], j["png"], int(j.get("px", 512)), j.get("colour"), j.get("bg"))
        except Exception as e:                            # noqa: BLE001 - one bad icon: the scene shows its label
            bad += 1
            print(f"[raster_icons] {j['svg']}: {e}", flush=True)
    print(f"[raster_icons] {len(jobs) - bad}/{len(jobs)} icons", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
