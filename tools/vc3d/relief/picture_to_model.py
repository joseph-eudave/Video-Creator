"""One picture of an object on a plain light background -> a sculpted, textured GLB (Blender, no AI model needed).

The outline is inflated and the shading carved in (dark = deep), so the result holds up from the front, turned up to
about 35 degrees; the back is closed but flat. For an object seen from every side use vc trellis.
Run: blender -b -P tools/vc3d/relief/picture_to_model.py -- <picture.png> <model.glb> [--grey 0.7] [--shade 1] [--depth 0.4] [--carve 0.2]
"""
import argparse
import sys
from pathlib import Path

import bpy
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("picture")
ap.add_argument("glb")
ap.add_argument("--grey", type=float, default=0.7, help="0 keeps the colours, 1 is grey")
ap.add_argument("--shade", type=float, default=1.0, help="under 1 darkens the colours")
ap.add_argument("--depth", type=float, default=0.4, help="thickness as a fraction of the height")
ap.add_argument("--carve", type=float, default=0.2, help="how deep dark parts go")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
N = 420


def blur(x, r, times=3):
    k = np.ones(2 * r + 1) / (2 * r + 1)
    for _ in range(times):
        for ax in (0, 1):
            x = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, "edge"), k, "valid"), ax, x)
    return x


bpy.ops.wm.read_factory_settings(use_empty=True)
img = bpy.data.images.load(str(Path(a.picture).resolve()))
W, H = img.size
px = np.array(img.pixels[:], "f").reshape(H, W, 4)[..., :3]                     # row 0 is the bottom
ys, xs = (np.linspace(0, s - 1, N).round().astype(int) for s in (H, W))
s = px[np.ix_(ys, xs)]
lum = s @ np.array([0.3, 0.59, 0.11])
mask = blur((((s.max(2) - s.min(2)) > 0.045) | (lum < 0.6)).astype("f"), 2) > 0.6
seen = np.zeros_like(mask)                                                      # keep the piece in the middle only
seen[N // 2, N // 2 - 40:N // 2 + 40] = mask[N // 2, N // 2 - 40:N // 2 + 40]
while True:
    grow = seen | np.roll(seen, 1, 0) | np.roll(seen, -1, 0) | np.roll(seen, 1, 1) | np.roll(seen, -1, 1)
    grow &= mask
    if (grow == seen).all():
        break
    seen = grow
mask = seen
h = np.zeros((N, N))
for _ in range(6000):                                                           # a membrane blown up over the outline
    h = np.where(mask, (np.roll(h, 1, 0) + np.roll(h, -1, 0) + np.roll(h, 1, 1) + np.roll(h, -1, 1)) / 4 + 1, 0)
puff = np.sqrt(h / h.max())
inside = np.where(mask, lum, lum[mask].mean())
rel = blur(inside, 5) - lum[mask].mean()
z = puff ** 0.7 * a.depth * 0.6 + np.clip(rel, -0.5, 0.25) * a.carve * 2 * np.minimum(1, puff * 2.5)
z = np.where(mask, np.maximum(blur(z, 3), 0.0), 0)

idx = -np.ones((N, N), int)
idx[mask] = np.arange(mask.sum())
r, c = np.nonzero(mask)
k = 1 / N
front = np.stack([(c - N / 2) * k * W / H, -z[r, c], (r - N / 2) * k], 1)
back = front * (1, 0, 1) + (0, 0.02, 0)
n = len(front)
q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
q = q[(q >= 0).all(1)]
edges = {}
for f in q:
    for e in zip(f, np.roll(f, -1)):
        edges[e] = edges.get(e, 0) + 1
rim = [(e[1], e[0], e[0] + n, e[1] + n) for e in edges if (e[1], e[0]) not in edges]
me = bpy.data.meshes.new("model")
me.from_pydata(np.concatenate([front, back]).tolist(), [],
               q.tolist() + (q[:, ::-1] + n).tolist() + [tuple(int(v) for v in f) for f in rim])
me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
uv = me.uv_layers.new(name="uv")
co = np.concatenate([np.stack([c / (N - 1), r / (N - 1)], 1)] * 2)
vi = np.empty(len(me.loops), int)
me.loops.foreach_get("vertex_index", vi)
uv.data.foreach_set("uv", co[vi].astype("f").ravel())

grey = (px @ np.array([0.3, 0.59, 0.11]))[..., None]
tex = bpy.data.images.new("colour", W, H)
tex.pixels.foreach_set(np.concatenate([(grey * a.grey + px * (1 - a.grey)) * a.shade, np.ones((H, W, 1), "f")], 2).astype("f").ravel())
tex.pack()
m = bpy.data.materials.new("silicone")
m.use_nodes = True
nt = m.node_tree
bsdf = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
t = nt.nodes.new("ShaderNodeTexImage")
t.image = tex
nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.55
me.materials.append(m)
ob = bpy.data.objects.new("model", me)
bpy.context.scene.collection.objects.link(ob)
bpy.ops.export_scene.gltf(filepath=str(Path(a.glb).resolve()), export_format="GLB", export_image_format="JPEG")
print("model", n * 2, "points", "height", float(z.max()))
