"""Image -> textured 3D model (GLB) with TRELLIS.2 on ComfyUI's native nodes (ComfyUI 0.48+, no custom nodes).

Why this and not Hunyuan3D: every Hunyuan3D licence excludes the EU (reports/3D AI assets and audio tools.md).
TRELLIS.2-4B is MIT; ComfyUI's native nodes dropped the NVIDIA non-commercial nvdiffrast dependency and Comfy
states the outputs are free for commercial use. The image encoder is DINOv3 (Meta's DINOv3 licence: commercial
use allowed, military-type uses banned) and background removal is BiRefNet (MIT). Pixal3D, which shares the
template, is NOT used (EU-gated licence on its model card).

Weights (ComfyUI/models/...), from Comfy-Org on Hugging Face, as ComfyUI's own template names them:
  diffusion_models/trellis_2_int8_convrot.safetensors (4.9 GB, int8: the one that can fit 8 GB)
  vae/trellis_2_shape_vae_bf16.safetensors, vae/trellis_2_texture_vae_bf16.safetensors
  clip_vision/dino_v3_L_naf_fp32.safetensors, background_removal/birefnet.safetensors

The graph is built here in ComfyUI's API format (no hand-exported JSON to drift): the TRELLIS.2 branch of the
template "3d_pixal3d_trellis2_image_to_model" with its sampler settings (steps, CFG override/rescale, shift 5),
the preview nodes wired straight through, and two choices for an 8 GB card:
  resolution 512: shape at the base 512 voxels, no upsample stage (least VRAM; the community 8 GB setting)
             1024 / 1536: + Trellis2UpsampleStage to that resolution (the template uses 1536)
  texture "vertex": colours painted on the vertices (fast, no UV unwrap); "baked": UV unwrap + PBR bake
             (base colour, metallic, roughness) like the template, without its normal/AO bakes.
Run: vc trellis <image.png> [--res 512] [--texture vertex|baked]. Start ComfyUI with --lowvram on the 3070.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import threading
import time
import urllib.parse
import uuid
from pathlib import Path

WEIGHTS = {"unet": "trellis_2_int8_convrot.safetensors", "shape_vae": "trellis_2_shape_vae_bf16.safetensors",
           "texture_vae": "trellis_2_texture_vae_bf16.safetensors", "dino": "dino_v3_L_naf_fp32.safetensors",
           "birefnet": "birefnet.safetensors"}
WEIGHT_DIRS = {"unet": "diffusion_models", "shape_vae": "vae", "texture_vae": "vae", "dino": "clip_vision",
               "birefnet": "background_removal"}
RESOLUTIONS = (512, 1024, 1536)
TEXTURES = ("vertex", "baked")
LICENCE = {"licence": "MIT (TRELLIS.2) + DINOv3 licence (encoder) + MIT (BiRefNet)", "commercial_ok": True,
           "engine": "trellis2", "source_url": "https://huggingface.co/microsoft/trellis.2-4b",
           "note": "generated locally with ComfyUI native TRELLIS.2 nodes (no nvdiffrast); Comfy states outputs "
                   "are free for commercial use (blog.comfy.org/p/trellis2-and-pixal3d-are-now-native)"}


class Graph:
    """A tiny builder for ComfyUI API-format prompts: add(type, **inputs) returns the node id; out(id, slot)."""

    def __init__(self):
        self.nodes: dict[str, dict] = {}

    def add(self, class_type: str, **inputs) -> str:
        nid = str(len(self.nodes) + 1)
        self.nodes[nid] = {"class_type": class_type, "inputs": inputs}
        return nid

    @staticmethod
    def out(nid: str, slot: int = 0) -> list:
        return [nid, slot]


def workflow(image_name: str, resolution: int = 512, texture: str = "vertex", seed: int = 42,
             faces: int = 200_000, texture_size: int = 2048, prefix: str = "vc_trellis2/model") -> dict:
    """The API prompt for one image already uploaded to ComfyUI's input folder."""
    if resolution not in RESOLUTIONS:
        raise ValueError(f"resolution must be one of {RESOLUTIONS}")
    if texture not in TEXTURES:
        raise ValueError(f"texture must be one of {TEXTURES}")
    g, o = Graph(), Graph.out
    img = g.add("LoadImage", image=image_name)
    bgm = g.add("LoadBackgroundRemovalModel", bg_removal_name=WEIGHTS["birefnet"])
    mask = g.add("RemoveBackground", bg_removal_model=o(bgm), image=o(img))
    crop = g.add("ImageCropToMask", images=o(img), masks=o(mask), width=1024, height=1024, pad_factor=1.1,
                 grow_mask=0, background="#000000")
    dino = g.add("CLIPVisionLoader", clip_name=WEIGHTS["dino"])
    cond = g.add("Trellis2Conditioning", clip_vision_model=o(dino), image=o(crop))
    unet = g.add("UNETLoader", unet_name=WEIGHTS["unet"], weight_dtype="default")
    svae = g.add("VAELoader", vae_name=WEIGHTS["shape_vae"])
    tvae = g.add("VAELoader", vae_name=WEIGHTS["texture_vae"])
    # sampler models as in the template ("to match the original default pipeline behaviour")
    m_struct = g.add("ModelSamplingSD3", shift=5.0, model=o(g.add("RescaleCFG", multiplier=0.7, model=o(
        g.add("CFGOverride", model=o(unet), cfg=1.0, start_percent=0.667, end_percent=1.0)))))
    m_shape = g.add("RescaleCFG", multiplier=0.5, model=o(
        g.add("CFGOverride", model=o(unet), cfg=1.0, start_percent=0.769, end_percent=1.0)))

    def ksampler(model, pos, neg, latent, s, steps, cfg, scheduler="normal"):
        return g.add("KSampler", model=model, seed=s, steps=steps, cfg=cfg, sampler_name="euler",
                     scheduler=scheduler, positive=pos, negative=neg, latent_image=latent, denoise=1.0)

    lat = g.add("EmptyTrellis2LatentStructure", batch_size=1)
    s_struct = ksampler(o(m_struct), o(cond, 0), o(cond, 1), o(lat), seed + 14, 12, 7.5)
    voxel = g.add("VaeDecodeStructureTrellis2", samples=o(s_struct), vae=o(svae), resolution="32")
    shape = g.add("Trellis2ShapeStage", positive=o(cond, 0), negative=o(cond, 1), voxel=o(voxel))
    s_shape = ksampler(o(m_shape), o(shape, 0), o(shape, 1), o(shape, 2), seed, 20, 7.5)
    stage, latent = shape, s_shape
    if resolution > 512:
        up = g.add("Trellis2UpsampleStage", positive=o(shape, 0), negative=o(shape, 1), shape_latent=o(s_shape),
                   vae=o(svae), target_resolution=resolution)
        latent = ksampler(o(m_shape), o(up, 0), o(up, 1), o(up, 2), seed, 12, 7.5, "simple")
        stage = up
    dec = g.add("VaeDecodeShapeTrellis", samples=o(latent), vae=o(svae))
    tex = g.add("Trellis2TextureStage", positive=o(stage, 0), negative=o(stage, 1), shape_latent=o(latent))
    s_tex = ksampler(o(unet), o(tex, 0), o(tex, 1), o(tex, 2), seed + 1, 12, 1.0)
    colours = g.add("VaeDecodeTextureTrellis", samples=o(s_tex), vae=o(tvae), shape_subdivides=o(dec, 1))
    mesh = g.add("MeshSmoothNormals", crease_angle=180.0,
                 mesh=o(g.add("DecimateMesh", mesh=o(dec, 0), target_face_count=faces, placement_mode="midpoint")))
    if texture == "vertex":
        final = g.add("PaintMesh", mesh=o(mesh), voxel_colors=o(colours))
    else:
        uv = g.add("UnwrapMesh", mesh=o(mesh), segmenter="pec", resolution=texture_size, padding=1,
                   weld_distance=0.0002)
        bake = g.add("BakeTextureFromVoxel", mesh=o(uv), voxel_colors=o(colours), texture_size=texture_size,
                     reference_mesh=o(dec, 0))
        final = g.add("ApplyTextureToMesh", mesh=o(uv), base_color=o(bake, 0), metallic=o(bake, 1),
                      roughness=o(bake, 2))
    g.add("SaveGLB", mesh=o(g.add("MeshToFile3D", mesh=o(final))), filename_prefix=prefix)
    return g.nodes


def missing_weights(models_dir: Path) -> list[str]:
    """Weight files ComfyUI does not have yet (relative paths under models/)."""
    return [f"{WEIGHT_DIRS[k]}/{f}" for k, f in WEIGHTS.items() if not (models_dir / WEIGHT_DIRS[k] / f).is_file()]


def upload(base: str, image: Path) -> str:
    """POST /upload/image (multipart); returns the name ComfyUI stored it under."""
    import urllib.request
    boundary = uuid.uuid4().hex
    name = f"vc_{hashlib.sha256(image.read_bytes()).hexdigest()[:12]}{image.suffix.lower()}"
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\n"
            f"Content-Type: application/octet-stream\r\n\r\n").encode() + image.read_bytes() + \
        f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(base.rstrip("/") + "/upload/image", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        res = json.loads(r.read())
    return (res.get("subfolder") + "/" if res.get("subfolder") else "") + res["name"]


def output_files(history_entry: dict) -> list[dict]:
    """Every saved file in a /history entry whose name ends in a 3D extension (SaveGLB reports them under a key
    that has changed across ComfyUI versions, so look in all of them)."""
    out = []
    for node_out in (history_entry.get("outputs") or {}).values():
        for items in node_out.values():
            for it in items if isinstance(items, list) else []:
                if isinstance(it, dict) and str(it.get("filename", "")).lower().endswith((".glb", ".gltf")):
                    out.append(it)
    return out


class VramWatch:
    """Peak GPU memory during a run, from nvidia-smi every 0.5 s (whole-GPU figure, so includes the desktop)."""

    def __init__(self, interval: float = 0.5):
        self.peak_mib, self.interval, self._stop = 0, interval, threading.Event()
        self._t = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        exe = shutil.which("nvidia-smi")
        while exe and not self._stop.is_set():
            try:
                r = subprocess.run([exe, "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                   capture_output=True, text=True, timeout=5)
                self.peak_mib = max(self.peak_mib, int(r.stdout.split()[0]))
            except (subprocess.SubprocessError, OSError, ValueError, IndexError):
                pass
            self._stop.wait(self.interval)

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self._t.join(timeout=5)


def generate(base: str, image: Path, lib: Path, resolution: int = 512, texture: str = "vertex", seed: int = 42,
             timeout_s: int = 3600, log=print) -> dict:
    """Run TRELLIS.2 on one image; the GLB goes to library/models/trellis2/<hash>/model.glb with licence.json and
    run.json (seconds, peak VRAM, settings). Cached by image + settings. Raises ComfyError on any failure."""
    from engines import comfyui
    image = Path(image)
    settings = {"resolution": resolution, "texture": texture, "seed": seed}
    h = hashlib.sha256(image.read_bytes() + json.dumps(settings, sort_keys=True).encode()).hexdigest()[:16]
    folder = lib / "models" / "trellis2" / h
    glb = folder / "model.glb"
    if glb.exists():
        return json.loads((folder / "run.json").read_text(encoding="utf-8")) | {"glb": str(glb), "cached": True}
    if not comfyui.alive(base):
        raise comfyui.ComfyError(f"ComfyUI not reachable at {base}; start it with --lowvram")
    name = upload(base, image)
    wf = workflow(name, resolution, texture, seed, prefix=f"vc_trellis2/{h}")
    log(f"trellis2: {image.name} at {resolution} ({texture} colours), queued")
    t0 = time.time()
    with VramWatch() as vram:
        res = comfyui._http(base, "/prompt", {"prompt": wf, "client_id": uuid.uuid4().hex})
        if "error" in res:
            raise comfyui.ComfyError(f"ComfyUI rejected the workflow: {json.dumps(res)[:800]}")
        pid = res["prompt_id"]
        while True:
            hist = comfyui._http(base, f"/history/{pid}")
            entry = hist.get(pid)
            if entry:
                st = entry.get("status", {})
                if st.get("status_str") == "error":
                    raise comfyui.ComfyError(f"TRELLIS.2 run failed: {json.dumps(st.get('messages'))[-1200:]}")
                if st.get("completed"):
                    break
            if time.time() - t0 > timeout_s:
                raise comfyui.ComfyError(f"TRELLIS.2 did not finish in {timeout_s}s")
            time.sleep(2)
    files = output_files(entry)
    if not files:
        raise comfyui.ComfyError("TRELLIS.2 finished but saved no GLB")
    f = files[0]
    q = urllib.parse.urlencode({"filename": f["filename"], "subfolder": f.get("subfolder", ""),
                                "type": f.get("type", "output")})
    data = comfyui._http(base, f"/view?{q}", timeout=300)
    folder.mkdir(parents=True, exist_ok=True)
    glb.write_bytes(data if isinstance(data, bytes) else json.dumps(data).encode())
    run = {**settings, "seconds": round(time.time() - t0, 1), "peak_vram_mib": vram.peak_mib,
           "bytes": glb.stat().st_size, "image": image.name}
    (folder / "run.json").write_text(json.dumps(run, indent=1), encoding="utf-8")
    (folder / "licence.json").write_text(json.dumps({**LICENCE, "path": str(folder), "input": image.name}, indent=2),
                                         encoding="utf-8")
    log(f"trellis2: {glb} in {run['seconds']} s, peak VRAM {run['peak_vram_mib']} MiB")
    return run | {"glb": str(glb), "cached": False}
