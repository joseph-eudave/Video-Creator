# MiniMax H3 performance and quality pipeline proposal

Date: 2026-12-20  
Target: ComfyUI on Windows, RTX 3070 8 GB, 32 GB system RAM  
Status: research proposal; requirements updated 2026-12-20; no models or custom nodes installed

## Executive recommendation

Use the owner-proposed Turbo starting point as the **fast production candidate**: v4 step-600 EMA LoRA at strength 1.0, 8 steps, Euler, Beta scheduler. Keep a non-Turbo dense reference for quality comparisons. Test Spectrum as a second, independently measurable accelerator paired with the Turbo setup only after confirming the custom node's current compatibility. W4A8 can be evaluated as a memory-saving option, but do not assume it is fastest on RTX 3070: its benefit depends on supported kernels and actual Ampere throughput. Prefer the official pruned INT8 ConvRot checkpoint as the fallback comparison. For final resolution, test H3 at reduced pixel area followed by temporal latent upscaling or LTX-2.5 refinement. Do not combine several attention patches, quantizers, and acceleration LoRAs until each is independently validated.

The RTX 3070's 8 GB makes this a fit-and-throughput problem. The owner confirmed 32 GB system RAM; portrait (1080x1920) and landscape (1920x1080) delivery; 24 fps; durations from 30-40 seconds to a 10-minute maximum; and model audio plus other sources mixed in post. A 10-minute video is a sequence of multiple continuous shots, not one H3 generation. H3's native template supports outputs up to about 15 seconds, so longer sequences require a shot/segment workflow with explicit continuity references and editorial assembly. Other GPU-sharing processes remain unspecified. System RAM can keep a run alive through offload but does not make GPU execution faster. Published speedups are not transferable unless GPU, clip token count, sampler, precision, and decode are comparable.

## Evidence quality

Paper results establish algorithmic potential, not a 3070 result. Official ComfyUI/Hugging Face sources are strongest for supported workflows and file identity. GitHub implementations document compatibility and controls. Reddit and videos are useful leads, but timings and subjective quality are anecdotal and often omit settings. The study plan below is intended to settle those uncertainties on our exact machine.

## Compared approaches

| Area | Candidate | Expected benefit | Quality / compatibility risk | 3070 assessment |
|---|---|---|---|---|
| Baseline | Official native ComfyUI H3 T2V/I2V templates | Known-good graph, modalities and conditioning | Slow, memory heavy | Mandatory reference |
| Diffusion weights | Official INT8 ConvRot | Smaller weights; community reports near higher-precision quality | Kernel path and exact build matter | First choice to test |
| Diffusion weights | FP8 Scaled | Lower storage and possibly faster matmuls | Ampere RTX 3070 lacks newer native FP8 acceleration; quality reports mixed | Compare, don’t assume faster |
| Diffusion weights | BF16/FP16 | High-precision reference | Large VRAM footprint/offload | Quality control only if feasible |
| Text encoder | INT8 ConvRot / NVFP4 / lower-bit variants | Reduce encoder memory and load pressure | Prompt adherence may change; some variants community repacks | Test prompt suite; keep baseline encoder result |
| Attention | PyTorch SDPA / ComfyUI selected dense backend | Reliable baseline, exact attention | Can be slower | Always retain |
| Attention | SageAttention / memory efficient H3 patch | Faster or lower peak memory | Build compatibility; attention patch ordering | Candidate after baseline |
| Attention | Sol-Attn | Training-free sparse approximation, potentially large speedup at long sequences | Approximation changes output; fused kernels vary by architecture | High-priority candidate: ComfyUI-H3-MultiStream reports a 2.25x sparse result and recommends Sol-Attn, but hardware/config differ; verify Ampere path |
| Attention | SLA | Sparse-linear attention; H3 community nodes offer H3-specific routing | Paper's headline results are not H3/3070 guarantees; implementation-specific | Candidate for long/high-token clips |
| Attention | VSA | Learned sparse routing | Most checkpoint variants may lack required gate tensors; slower than Sol-Attn in one community benchmark | Lower priority unless checkpoint-compatible |
| Attention | VEDA | Learned sparse attention | RTX 30 code path is listed as ready but unverified; predictor inherits H3 license | Promising second-wave experiment, not yet proven on 3070 |
| Attention | Spark-Attn / SEE-Attn | Additional H3 sparse schemes and research | Maturity and Ampere compatibility vary; some are paper-stage | Track after Sol/SLA tests |
| Step reduction | FastH3 / turbo LoRA or distilled checkpoints | Fewer denoising steps | Can alter motion, detail, audio sync | Separate throughput tier; score side-by-side |
| Turbo workflow | v4 step-600 EMA, strength 1, 8 steps, Euler, Beta | Large reduction from native step count with a purpose-trained adapter | 4-step use may blur; quality/motion/audio still prompt-dependent | User-selected starting configuration; strong first benchmark arm |
| Spectrum | H3-specific feature forecast accelerator | Community tests report roughly 30-45% sampler-time reduction in some settings | Quality impact is disputed; reports of multi-shot timing/prompt issues, movement and oversaturation changes; timings from non-3070 GPUs | Test after Turbo baseline, including Turbo+Spectrum; keep final approval A/B |
| Caching | TeaCache, DeepCache, First Block Cache | Skip redundant work across steps | Drift/quality loss; H3-specific support required | Only use implementation explicitly supporting H3 |
| Video acceleration | VDN-H3 / Video DeltaNet | Hybrid attention claims faster-than-playback generation | Distinct model/workflow and quality claims need independent validation | High-interest alternative, not yet baseline |
| Upscaling | H3 latent temporal upscaler | Spatial/temporal upscaling in latent space | Community checkpoint maturity; may hallucinate detail | Most promising H3-family upscale experiment |
| Upscaling | LTX-2.5 upscaler/refiner | Stronger detail and native ComfyUI ecosystem | Identity drift, temporal changes, extra VRAM/time | Compare, especially with low denoise |
| Upscaling | RealPLKSR / conventional image upscaler before refiner | Cheap cleanup / sharpening | Framewise shimmer unless temporal handling follows | Useful preprocessing only |
| Video SR research | Upscale-A-Video, SATeCo, DC-VSR, one-step VSR | Temporal consistency and detail synthesis | Not necessarily ready-made H3 ComfyUI nodes | Research references, not plug-and-play choices |
| Workflow | Lower-resolution H3 then upscale | Cuts H3 token count and often total time | Detail must be reconstructed; possible flicker | Likely best quality-per-minute path |
| Workflow | Short chunks + references / H3 extender | Bounds context and supports longer videos | Seams, repeated motion, audio continuity | Required for 30-40 second pieces and 10-minute sequences; build continuity between shots |
| Workflow | First/last-frame and reference-to-video chaining | Gives adjacent shots shared visual anchors | Drift if references are weak or over-conditioned; cut joins may still need editorial treatment | Preferred continuity mechanism; benchmark handoff at every boundary |
| Runtime | Model offload, VAE tiling, chunked feed-forward | Avoids OOM | CPU/RAM transfers can dominate | Fit controls, benchmark total time |

## Proposed profiles

### A. Quality reference

- Official native H3 workflow and official INT8 ConvRot diffusion checkpoint.
- Dense ComfyUI attention; standard steps/scheduler and all intended conditioning.
- Target output size directly when it fits; record peak VRAM and decode cost.
- Save fixed prompt, seed, first/reference image, and audio prompt where applicable.

### B. Balanced 8 GB production candidate

- Same checkpoint and sampler.
- Quantized/offloaded encoder only if prompt adherence remains acceptable.
- First reduce resolution/pixel area; keep clip duration bounded.
- Try a single compatible attention optimization. For sparse attention, start with conservative routing, early dense steps/layers, and exact conditioning sinks where available.
- Decode and upscale in a separate stage. Test H3 latent temporal upscale first; LTX-2.5 refinement is a comparison, with low denoise and identity checks.

### C. Throughput experiment

- Start with v4 step-600 EMA LoRA at strength 1.0, 8 steps, Euler, Beta.
- Add Spectrum as a separate run and then a Turbo+Spectrum run; compare runtime and quality against Turbo-only and dense reference.
- Test W4A8 only with a verified Windows/Ampere kernel path. Compare against official INT8 ConvRot. Avoid NVFP4 assumptions: some H3 quantized variants or kernels target newer GPU generations.
- Test VDN-H3 as a separate pipeline/model option.
- Do not call either production-ready until motion, prompt adherence, temporal identity and audio are reviewed.

### D. Long-form continuous sequence workflow

- Plan the 10-minute piece as an ordered shot list with each shot generated as a bounded H3 segment within the template's supported duration (the current official T2V template says up to about 15 seconds).
- For every shot, store a continuity packet: approved tail frame or selected anchor frame, subject/environment/style description, camera and motion state, and the next shot's first-frame target. Use first/last-frame or reference-to-video conditioning when available. Keep reference images and prompts in the workflow record.
- Generate each segment at 24 fps and target aspect ratio. Avoid assuming that upsampling frame rate or independently generating adjacent shots will preserve movement.
- Review boundary pairs at normal speed and as contact sheets. If a seam fails, regenerate the next segment with stronger previous-shot references or use a deliberate cut/transition in the edit.
- Treat H3-generated audio as optional source material. Export it separately, mix it with narration, music and effects in post, and define which source is retained per shot. Do not depend on H3 to produce the final mix.
- Assemble the approved segments in the existing edit stage, with a versioned manifest mapping shot IDs to workflow, seed, references, outputs, audio takes and review status.
- Measure total approved minutes per GPU hour, including failed generations, upscale, decode and post assembly. Long-form consistency overhead can outweigh per-clip speedups.

## Benchmark design

Use 6-8 fixed prompts covering a subject turn, fast motion, camera movement, fine texture, text/signage, and an audio/dialogue case. For each prompt run the same seeds and compare a baseline plus one change at a time. Test both delivery aspect ratios, 24 fps, and short/medium/long segment durations within the supported template limits. Add a chained multi-shot test with shared continuity anchors. Record ComfyUI revision, model hashes, node revisions, GPU driver/CUDA/PyTorch versions, precision, steps, attention method/settings, encoder mode, wall time split by load/encode/denoise/decode/upscale, peak VRAM, system RAM peak, and OOM/offload behavior.

Score blind 1-5 for prompt adherence, subject identity, motion continuity, fine detail, flicker/warping, audio quality/sync, and overall preference. Keep speed only when quality is within an agreed tolerance; report quality-per-minute and successful-run rate, not only seconds per iteration. Generate a contact sheet and short motion strips for review. This benchmark is a proposal; it has not been run.

## Rollout sequence

1. Freeze ComfyUI version and capture official dense INT8 baseline.
2. Compare encoder precision/offload and diffusion weight alternatives separately.
3. Evaluate dense attention backends; then one Ampere-compatible sparse method.
4. Evaluate step distillation and VDN-H3 independently.
5. Compare direct target-size render against low-resolution H3 plus H3 latent temporal upscale and LTX-2.5 refine.
6. Lock a quality profile and throughput profile in versioned workflow JSON; document weights, licenses, node commits, and known caveats.

## At least 20 primary research and implementation references

1. [MiniMax H3 official model card](https://huggingface.co/MiniMaxAI/MiniMax-H3) — model capability and official files.
2. [Comfy-Org MiniMax-H3 weights](https://huggingface.co/Comfy-Org/MiniMax-H3) — ComfyUI-repacked assets and quantized variants.
3. [ComfyUI H3 T2V template](https://github.com/Comfy-Org/workflow_templates/blob/main/templates/video_minimax_h3_t2v.json) — native graph baseline.
4. [ComfyUI H3 I2V template](https://github.com/Comfy-Org/workflow_templates/blob/main/templates/video_minimax_h3_i2v.json) — image-conditioned baseline.
5. [MiniMax H3 integration index](https://github.com/MiniMax-AI/awesome-minimax-h3-integration) — official/community integration discovery.
6. [Sol-Attn paper](https://arxiv.org/abs/2607.24027) — training-free dynamic sparse attention.
7. [NVIDIA Sol-Attn project](https://research.nvidia.com/labs/eai/publication/sol-attn/) — paper results and implementation context.
8. [ComfyUI-SolAttn-H3](https://github.com/quzopl/ComfyUI-SolAttn-H3) — H3-specific kernel and correctness gate.
9. [SLA paper](https://arxiv.org/abs/2509.24006) — sparse-linear attention; reported Wan results are not H3 benchmarks.
10. [SLA2](https://arxiv.org/abs/2602.12675) — learnable routing and quantization-aware training direction.
11. [ComfyUI UtilsCollection](https://github.com/silveroxides/ComfyUI-UtilsCollection) — H3 SLA and memory attention options.
12. [WAS H3 Sparse Attention node](https://comfy.icu/node/WASH3SparseAttention) — Spark, Sol, SLA and VSA controls.
13. [SEE-Attn](https://arxiv.org/abs/2612.22110) — H3-targeted attention research; assess implementation maturity.
14. [Frame-Aware Sparse Attention](https://arxiv.org/abs/2612.16349) — frame-aware sparse routing research.
15. [TeaCache paper](https://arxiv.org/abs/2411.19108) — timestep-aware reuse for video diffusion.
16. [TeaCache implementation](https://github.com/ali-vilab/TeaCache) — reference implementation; verify H3 support before use.
17. [DeepCache CVPR 2024](https://openaccess.thecvf.com/content/CVPR2024/papers/Ma_DeepCache_Accelerating_Diffusion_Models_for_Free_CVPR_2024_paper.pdf) — training-free feature reuse.
18. [FastH3 inference example](https://github.com/hao-ai-lab/FastVideo/blob/main/examples/inference/lora/minimax_h3_lora_inference.py) — distilled adapter workflow.
19. [VDN-H3](https://github.com/OpenVDN/vdn-minimax-h3) — hybrid attention H3 implementation.
20. [H3 temporal latent upscaler](https://huggingface.co/George0667/MiniMax_Temporal_Upscaler) — H3-specific latent spatial/temporal upscale.
21. [LTX-2.5 model card](https://huggingface.co/Lightricks/LTX-2.5) — alternate ComfyUI upscaler/refiner family.
22. [LTX official asset compatibility](https://docs.ltx.io/open-source-model/reference/workflow-asset-compatibility) — workflow/model compatibility constraints.
23. [Upscale-A-Video, CVPR 2024](https://openaccess.thecvf.com/content/CVPR2024/html/Zhou_Upscale-A-Video_Temporal-Consistent_Diffusion_Model_for_Real-World_Video_Super-Resolution_CVPR_2024_paper.html) — temporal VSR method.
24. [SATeCo](https://arxiv.org/abs/2403.17000) — spatial adaptation and temporal coherence for diffusion VSR.
25. [DC-VSR](https://arxiv.org/abs/2502.03502) — spatial and temporal attention propagation for video SR.
26. [One-Step Diffusion for Detail-Rich, Temporally Consistent VSR](https://proceedings.neurips.cc/paper_files/paper/2025/hash/fc28053a08f59fccb48b11f2e31e81c7-Abstract-Conference.html) — efficient generative VSR direction.
27. [FlashAttention-2](https://arxiv.org/abs/2307.08691) — exact memory-efficient attention; hardware/kernel support still matters.
28. [FramePack](https://github.com/lllyasviel/FramePack) — bounded-context low-VRAM video generation reference, distinct model architecture.
29. [RTX 3070 H3 community benchmark discussion](https://www.reddit.com/r/StableDiffusion/comments/1vxdbri/best_minimax_h3_optimization/) — useful lead, anecdotal evidence.
30. [INT8 vs FP8 H3 discussion](https://www.reddit.com/r/StableDiffusion/comments/1w819yw/minimax_h3_int8_vs_fp8/) — community comparison lead, not controlled benchmark.
31. [H3 8 GB workflow discussion](https://www.reddit.com/r/StableDiffusion/comments/1wcartx/whats_the_gold_standard_for_speed_enhancements/) — low-VRAM workflow leads.
32. [H3 Turbo Spectrum Reddit discussion](https://www.reddit.com/r/StableDiffusion/comments/1w1gth0/minimax_h3_with_spectrum_node_what_are_the/) — mixed user reports on speed, quality, and multi-shot behavior.
33. [Spectrum H3 node and benchmark report](https://github.com/xmarre/ComfyUI-Spectrum-MiniMax-H3) — implementation and upstream benchmark (RTX PRO 6000, not 3070).
34. [Turbo v4 configuration reference](https://huggingface.co/BennyDaBall/MiniMax-H3-Workflows) — v4 step-600 EMA, strength 1, 8 steps, Euler/Beta.
35. [Turbo comparison set](https://jo-nike.github.io/h3-turbo-eval/) — same-prompt comparison material and configurations.

## Open questions before implementation

- Whether other workloads share the GPU during generation.
- Territory/revenue conditions for MiniMax commercial rights; free local commercial use is not universal. Current ComfyUI docs say the free community license covers use outside US/EU/UK/Korea under $20M annual revenue, with attribution; the excluded territories or higher revenue require a paid license. Verify official terms before production.
- Exact shot duration policy within the 30-40 second and 10-minute deliverable range; official template caps a single generated output around 15 seconds.

## Decision

The owner prefers free commercial-use assets, confirmed 1080x1920 and 1920x1080 outputs, 32 GB RAM, 24 fps, 30-40 second to 10-minute deliverables assembled from continuous shots, model audio plus other sources mixed in post, and said identity preservation is not needed and on-frame text will be composited separately. Owner recommends v4 step-600 EMA Turbo LoRA strength 1, 8 steps, Euler/Beta as the starting point and wants Spectrum plus W4A8 evaluated. Public Reddit results are mixed on Spectrum quality, so Turbo-only and Turbo+Spectrum need blind comparisons; most published timings are not RTX 3070 results. No weights, packages, or custom nodes were downloaded or installed. No Reddit AI or Grok integration is connected in this environment; public Reddit search was used, but no prompt was submitted to either product. Next step is a controlled benchmark after confirming GPU contention and that GPU work is clear. Prefer permissively licensed assets; H3 itself has territory/revenue conditions, so do not treat free weights as universally free commercial rights.
