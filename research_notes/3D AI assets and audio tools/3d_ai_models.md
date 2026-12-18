# Open image-to-3D / text-to-3D models for 8 GB VRAM (commercial use from Spain/EU) + MiniMax H3 fact check

Research date: 2026-12-13. Target: RTX 3070 8 GB, 32 GB RAM, Windows, ComfyUI + Blender 5.3, monetised YouTube channel operated from Spain (EU).

## Q1. Which open 3D generation models are current, high quality, 8 GB-capable and commercially usable from the EU? (ranked)

### Takeaway
The best EU-safe choice in late 2026 is **TRELLIS.2 (Microsoft, MIT code + weights)**, now running as **native ComfyUI core nodes** (since Aug 31, 2026) with PBR texture baking and community reports of ~6-8 GB peak VRAM at 512³ with low-VRAM mode. **Pixal3D (TencentARC, May 2026)** is arguably higher quality and is also native in ComfyUI, but its licence is contradictory (GitHub says MIT; the Hugging Face card says a custom "pixal3d-license" with EU access disallowed) and is therefore flagged as risky. All **Hunyuan3D** community licences (2.0, 2mini, 2.1, and reportedly Omni) exclude the EU, UK and South Korea, so they are **not usable from Spain**.

### Ranked shortlist (for this user)
1. **TRELLIS.2-4B (Microsoft)**: MIT code and weights, plus the DINOv3 licence for the bundled image encoder. Native ComfyUI. PBR textures. Best overall EU-safe pick. Needs 8 GB tuning (512³, low-VRAM mode, `--lowvram`).
2. **Direct3D-V3 (wushuang98, MIT + DINOv3)**: Comfy-Org has repackaged it, with **int8** variants at 512/1024/1536 resolutions, which makes it a plausible 8 GB candidate. Texture support and VRAM are not documented (unverified).
3. **TripoSG (VAST, MIT)**: shape only (no texture). The official card asks for ">8GB VRAM", so 8 GB is borderline. It has a ComfyUI node (fredconex/ComfyUI-TripoSG). Pair it with a separate texturing step.
4. **Step1X-3D (StepFun, Apache-2.0 per secondary source)**: textured. Geometry 1.3B + texture 3.5B. Community ComfyUI node exists. No official VRAM figure; likely >8 GB for the texture stage (unverified).
5. **SPAR3D / SF3D (Stability)**: fast, around 8 GB, UV-textured or PBR GLB. Under the Stability Community License, commercial use is free below US$1M annual revenue, with an Enterprise licence needed above that. Lower fidelity.
6. **TripoSR (MIT)**: very fast, low VRAM, older (2024) and low quality. A fallback only.
7. **Pixal3D (TencentARC)**: high quality, but its licence status is contradictory and EU-gated on HF. **Avoid until the licence is clarified.**
- **Excluded for EU use:** Hunyuan3D 2.0 / 2mini / 2mv / 2.1 / Omni (territory excludes the EU, UK and South Korea).

### Cited Findings
**TRELLIS.2**
- 4B-parameter flow-matching transformer. Single image to a mesh with PBR materials. MIT License. Official requirement is ">=24GB" NVIDIA, verified on A100/H100. About 3 s at 512³, ~17 s at 1024³ and ~60 s at 1536³ on an H100. — [HF model card](https://huggingface.co/microsoft/trellis.2-4b); [project page](https://microsoft.github.io/TRELLIS.2)
- The NVIDIA NIM packaging falls under the NVIDIA Open Model Agreement and also needs acceptance of Meta's DINOv3 licence. — [NGC catalog](https://catalog.ngc.nvidia.com/orgs/nim/microsoft/containers/trellis.2/-)
- Comfy blog (Aug 31, 2026): "Trellis.2 and Pixal3D now run natively in ComfyUI" as core nodes. The original pipeline's nvdiffrast/nvdiffrec dependencies (NVIDIA non-commercial licence) were **removed** in the native integration, and Comfy says outputs are free to use commercially. Outputs base colour, roughness and metallic maps, plus a UV unwrap node, normal/AO baking, and Remesh/Decimate/Fill Holes nodes. — [Comfy blog](https://blog.comfy.org/p/trellis2-and-pixal3d-are-now-native); [Comfy docs tutorial](https://docs.comfy.org/tutorials/3d/trellis2.md)
- Community 8 GB data: one guide reports an RTX 3060 "8GB" peak of ~6.2 GB at 512³ (~60 s) and ~7.8 GB at 1024³ (~180 s) with low-VRAM mode. It recommends `--lowvram`. This comes from a single, unverified site. — [trellis2.app low-VRAM guide](https://trellis2.app/blog/trellis-2-low-vram)
- The community Windows fork (StableProjectorz) is "optimized ... to fit better into 8GB gpus, even with 1024³ voxels". It has a one-click Windows installer (Py 3.11, CUDA 12.8, Torch 2.8) and produces a PBR GLB (base colour, roughness, metallic, opacity) with 4096 textures. Note: that fork still ships nvdiffrast/nvdiffrec, which have their own licences. — [GitHub fork](https://github.com/IgorAherne/TRELLIS.2-stableprojectorz)
- Alternative custom node: [visualbruno/ComfyUI-Trellis2](https://github.com/visualbruno/ComfyUI-Trellis2)
- AssetFurnace notes that TRELLIS.2 is "highest fidelity" but has colour drift on flat or vector-style illustrations. — [AssetFurnace repo](https://github.com/Bingeljell/image-to-3dlab)

**Pixal3D**
- TencentARC. Paper arXiv 2605.10922 (May 2026). Inference code released in May 2026. Built on the TRELLIS.2 backbone (main branch) and Direct3D-S2 (paper branch). GLB with PBR textures. Has a low-VRAM mode (on-demand loading, 1024 default resolution). The HF README states the MIT License. — [HF card](https://huggingface.co/TencentARC/Pixal3D); [GitHub](https://github.com/TencentARC/Pixal3D)
- **Conflict:** HF model-card metadata has been reported as `license: other` / "pixal3d-license" with `extra_gated_eu_disallowed: true`, and an HF discussion complains of custom terms restricting commercial use. — [HF discussion](https://huggingface.co/TencentARC/Pixal3D/discussions/2); [HF README](https://huggingface.co/TencentARC/Pixal3D/blob/main/README.md)
- The authors run it on 16 GB NVIDIA, ~3 min on an RTX 4090. AssetFurnace calls it the "best results we have". — [AssetFurnace repo](https://github.com/Bingeljell/image-to-3dlab)

**Direct3D-V3**
- Comfy-Org repackage. Original wushuang98/Direct3D-V3 under MIT, with the DINOv3 encoder under the DINOv3 License. 512/1024/1536 variants in fp16/bf16/int8. — [Comfy-Org HF](https://huggingface.co/Comfy-Org/Direct3D-v3)

**Hunyuan3D (Tencent)**
- The 2.0 and 2.1 licences define Territory as "worldwide ... excluding the territory of the European Union, United Kingdom and South Korea". Use outside the Territory is unlicensed. — [Hunyuan3D-2 LICENSE](https://huggingface.co/tencent/Hunyuan3D-2/blob/main/LICENSE); [2.1 LICENSE mirror](https://gitserver.onethingai.com/ai-models/Hunyuan3D-2.1/raw/branch/main/LICENSE); [ScanCode entry](https://scancode-licensedb.aboutcode.org/tencent-hunyuan-3d-2.0-cla.html)
- The 2mini licence carries the same exclusion. — [2mini commit](https://huggingface.co/tencent/Hunyuan3D-2mini/commit/c2da20435b154a4437a6fa319ecb4a57e23a14d3)
- Hunyuan3D-Omni is listed as not licensed in the EU (third-party summary). — [DeepWiki](https://deepwiki.com/Tencent-Hunyuan/Hunyuan3D-Omni/6.1-licensing-and-legal)
- Hunyuan3D-2.1 on NVIDIA needs 24 GB+ (the paint stage uses ~21 GB) and Linux only, per AssetFurnace. — [AssetFurnace](https://github.com/Bingeljell/image-to-3dlab)
- Hunyuan3D 3.x/3.1: Replicate hosts "hunyuan-3d-3.1", but I found no evidence of open weights. — [Replicate](https://replicate.com/tencent/hunyuan-3d-3.1)

**Others**
- TripoSG: card requires a CUDA GPU ">8GB VRAM". MIT. — [HF](https://huggingface.co/VAST-AI/TripoSG); ComfyUI node — [fredconex/ComfyUI-TripoSG](https://comfy.icu/extension/fredconex__ComfyUI-TripoSG)
- Step1X-3D: geometry 1.3B, texture 3.5B. Community ComfyUI node. — [HF](https://huggingface.co/stepfun-ai/Step1X-3D); [ComfyUI-Step1X-3D](https://comfy.icu/extension/Yuan-ManX__ComfyUI-Step1X-3D). A secondary source lists Step1X-3D as Apache-2.0 and Direct3D-S2/TripoSG as MIT, all commercial-OK. — [creativeainews](https://www.creativeainews.com/articles/best-open-source-ai-3d-models-2026/)
- SF3D / SPAR3D: Stability Community License, free for commercial use under US$1M annual revenue, Enterprise licence above that. User owns outputs. Gated HF download. SF3D's README wording is inconsistent. — [SF3D HF](https://huggingface.co/stabilityai/stable-fast-3d); [SPAR3D announcement](https://stability.ai/news/stable-point-aware-3d); [Stability license](https://stability.ai/license)
- TripoSR: MIT, very fast on small GPUs (secondary source). — [aitoolsdirectory](https://aitoolsdirectory.si/blog/best-free-open-source-image-to-3d-ai-models-2026)
- ComfyUI-3D-Pack bundles many of these (TripoSR, SF3D, InstantMesh, etc.). — [GitHub](https://github.com/MrForExample/ComfyUI-3D-Pack)
- **UniRig (VAST, auto-rigging):** needs a CUDA GPU with at least 8 GB per the repo. Third-party summaries say MIT for code, but the checkpoints and data (Rig-XL, VRoid, Objaverse) may carry other terms. — [GitHub](https://github.com/VAST-AI-Research/UniRig); [README](https://raw.githubusercontent.com/VAST-AI-Research/UniRig/main/README.md)
- **PartCrafter (part-segmented meshes):** MIT per mirrors and listings (one review site says no explicit licence). — [awesome.ecosyste.ms](https://awesome.ecosyste.ms/projects/github.com%2Fwgsxm%2FPartCrafter); [arXiv](https://arxiv.org/html/2506.05573v1)

### Inferences
- For an RTX 3070 8 GB, start with **native ComfyUI TRELLIS.2 at 512³ with low-VRAM mode**. Then use ComfyUI's Remesh/Decimate and UV/bake nodes and import the GLB into Blender. Expect roughly 1-3 min per asset. Using the native Comfy nodes avoids the nvdiffrast non-commercial dependency.
- Direct3D-V3 int8 is the most promising second option for 8 GB, but it needs a hands-on test.
- The user's revenue is presumably far below $1M, so SF3D/SPAR3D are legally fine as fast fallbacks.
- The DINOv3 licence (used by TRELLIS.2, Pixal3D and Direct3D-V3) bans only military, weapons and similar uses. Animated lessons are unaffected.

### Gaps
- No official 8 GB benchmark for TRELLIS.2, Direct3D-V3, Step1X-3D or Direct3D-S2. The 8 GB figures are community or single-site claims.
- Pixal3D's actual current licence: GitHub MIT versus HF custom/EU-gated is unresolved. Check the LICENSE file on both before use.
- Not verified this session: Hi3DGen's licence (no source found), InstantMesh (2024, Apache-2.0 from memory, unverified), Direct3D-S2's official VRAM figure, and TripoSF.
- Hunyuan3D 3.x open-weights status and licence were not found. Assume the EU exclusion continues, given Tencent's consistent pattern.

## Q2. MiniMax H3: what is it, is it open, does it run on 8 GB, and is it usable from Spain?

### Takeaway
MiniMax H3 **is real and is an open-weights video model** (33B omni-modal video and audio generator, up to 2K, 4-15 s, with ComfyUI templates). Community quants make an **8 GB run technically possible but marginal**: one report shows 640p, 5 s, ~12-20 min with a pruned INT8 model and 32 GB RAM. 12 GB+ is the realistic floor. **Crucially, the MiniMax H3 Community Licence excludes the EU (plus the UK, South Korea and the USA)**, so a Spain-based user is **not licensed** to run the weights locally without a separate deal. The claim "MiniMax H3 is robust and versatile now for 8 GB" is **false on robustness and unusable on licence grounds**. Note: the vidIQ connector in this environment offers "minimax-h3" as a hosted, cloud credit-based model. That is a different legal footing (vidIQ's service terms) from running the weights locally.

### Cited Findings
- Omni-modal: text, image, video and audio in; video with stereo audio out, up to 2K, 4-15 s, 24 fps, 32 kHz audio, 21:9 to 9:16. The H3-Omni-Transformer has 33B dense parameters (~13B in AdaLN branches that can be skipped for inference). BF16 checkpoints. The example uses `--num-gpus 4`. ComfyUI T2V/R2V templates are provided. Not open-sourced: H3-Context-IR (hosted API), H3-Regenerate-2K (not yet released), and sparse attention. — [Official HF card](https://huggingface.co/minimaxai/minimax-h3)
- Licence: grant is "Solely within the Applicable Territory". Excluded Territories are "the European Union, the United Kingdom, the Republic of Korea and the United States of America". "Any such use outside the Applicable Territory is not authorized". Separate authorisation is required above US$20M revenue. "MiniMax claims no rights over the Outputs". Users in excluded regions must contact MiniMax and use an application form. — [LICENSE](https://huggingface.co/minimaxai/minimax-h3/blob/main/LICENSE)
- Community quants (GGUF Q2-Q5, INT4/INT8, NVFP4) appeared the day after open weights. — [ComfyUI Wiki, 2026-08-03](https://comfyui-wiki.com/en/news/2026-08-03-minimax-h3-community-quants)
- A pruned GGUF ranges from 8.9 GB (Q3_K_M, "~12 GB GPUs") to 21.6 GB. — [Abiray pruned GGUF](https://huggingface.co/Abiray/MiniMax-H3-Pruned-GGUF); [AlphaSignal](https://alphasignal.ai/news/minimax-h3-shrinks-to-8-9-gb-so-consumer-gpus-can-run-it)
- 8 GB evidence: one RTX 4060 Ti 8 GB + 32 GB RAM run, pruned INT8 + NVFP4 text encoder, 640p, 5 s, 15 steps, ~20 min cold / ~12 min with EasyCache. "12GB is currently the clearest practical starting point". 6 GB reports are scattered. RAM and offload OOMs are common. — [dev.to comparison (Aug 2026)](https://dev.to/tf6cool/i-compared-minimax-h3-runs-from-6gb-to-20gb-vram-heres-what-i-learned-2jpj)
- A related "H3-Image" variant is reported to run on 8 GB GPUs (headline only, not verified). — [AlphaSignal](https://alphasignal.ai/news/minimax-h3-image-runs-on-consumer-gpus-as-small-as-8gb)

### Inferences
- Even if it runs, the 3070's 8 GB at ~640p and 12-20 min per 5 s clip is not "robust". More importantly, local use from Spain breaches the licence. Treat local MiniMax H3 as **off-limits**.
- Using MiniMax H3 through a hosted provider such as vidIQ shifts the question to that provider's terms. That route was not researched here.

### Gaps
- No primary source checked for MiniMax H3's release date (community quants are dated early Aug 2026).
- Did not verify whether MiniMax's Hailuo or MiniMax-M text models have any 8 GB-runnable local variants. Hailuo video is, to my knowledge, API-only (unverified this session).

## Q3. Which open local video models run on 8 GB in late 2026, and under what licences?

### Takeaway
LTX-2.x (Lightricks) is commercially free under US$10M revenue but its standard setup is heavy. Wan 2.x is the usual Apache-2.0 option. Neither was fully verified for 8 GB in this session.

### Cited Findings
- LTX-2 community licence: commercial use is free below US$10M annual revenue (affiliates counted together). Wording varies between total revenue and ARR across Lightricks pages. — [ltx.io licence](https://ltx.io/model/license); [ScanCode LTX-2 CLA 2026](https://scancode-licensedb.aboutcode.org/ltx-2-cla-2026.html); [LTX-2.3 HF](https://huggingface.co/Lightricks/LTX-2.3/commit/86e8aeeefe1a8d29fbd76a8a6abb74bad8b53652)
- LTX quickstart files are ~66 GiB with "high GPU requirements" (third-party). — [innfactory](https://innfactory.ai/en/ai-models/lightricks-ltx/)
- Kijai hosts LTXV2 ComfyUI repackages (low-VRAM discussion exists). — [Kijai/LTXV2_comfy](https://huggingface.co/Kijai/LTXV2_comfy/discussions/32)

### Inferences
- For EU commercial use, LTX-2.x (<$10M) and Wan 2.x (Apache-2.0, from prior knowledge) are licence-safe. Both need GGUF or FP8 quantisation plus offloading on 8 GB.

### Gaps
- Wan 2.2 TI2V-5B licence (believed Apache-2.0) and 8 GB performance were not searched this session. Verify on the Wan-AI HF cards.
- No verified 8 GB benchmark for LTX-2.x on an RTX 3070.
