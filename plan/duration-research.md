# How long should each lesson be? — research note

2026-12-06 · feeds the `formats` defaults in `config/pipeline.json`.

## What the evidence says

| Source | Setting | Finding |
|---|---|---|
| Guo, Kim & Rubin 2014 (L@S), 6.9 M sessions on edX | MOOC lecture video | Engagement drops sharply past ~6 min; recommendation: segment into chunks under 6 min. Narrated presentations held attention ~3–6 min, instructor-present video ~6–9 min (as summarised by UW–Madison). |
| Pi & Hong (cited by UW–Madison) | Lecture video | Best post-test learning scores at 4–6 min. |
| Terra Explore, *Geoscience Communication* 2022 (48 TikTok videos) | Educational TikTok | Under 30 s: high average view duration but less engagement. Over 60 s: highest engagement. Lecture-style ~60 s: most reach and engagement. Preprint version: 40 s–2 min did best. |
| Short, long and segmented learning videos, 2024 (*Technology, Knowledge and Learning*) | YouTube learning videos + user study | Segmented videos produced higher learning gains than the same video unsegmented; length matters less if the video is split into meaningful segments. |
| Multiple-case MOOC study (arXiv 2204.03405) | MOOCs | No correlation found between length and drop-off; warns against a "magic number" and against splitting that cuts a line of reasoning. |
| Microlearning systematic review, *Heliyon* 2024 | Microlearning | Microlearning = one targeted objective delivered in seconds to minutes; the literature has no agreed duration. |
| UCSD multimedia guidance | Course video | Ideally under 12 min, never over 20 min. |
| Mayer's segmenting principle | Multimedia learning | Learner-paced segments beat one continuous presentation. |

## What it means for this pipeline

1. **Length follows the objective, not a clock.** One objective per lesson; the planner splits a topic until each lesson fits the format's window. This matches every source above and the microlearning definition.
2. **Short vertical (Shorts / Reels / TikTok): aim ~60 s, allow 40–90 s.** The only platform study of educational content found ~60 s lecture-style best for reach and engagement, and under-30 s clips weak on engagement. Our Fourier Short (~26 s) sits at the low end; good for a hook clip, short for a lesson.
3. **Horizontal micro-lesson: 3–6 min.** The ceiling is the 6-minute drop-off; narrated (no on-camera instructor) video, which is ours, held attention 3–6 min.
4. **Long / compilation per topic: chapters of ≤ 6 min, total ideally ≤ 12–15 min, never over 20 min.** Built from the same lessons, with chapter markers, so it stays segmented.
5. **Measure and adjust.** These are starting values. After publishing, average view duration and completion per length bucket feed back into the config (M7).

## Defaults written to config

```json
"formats": {
  "orientation": ["vertical"],
  "duration": ["short"],
  "short":   {"target_s": 60, "min_s": 40, "max_s": 90},
  "micro":   {"target_s": 240, "min_s": 180, "max_s": 360},
  "long":    {"chapter_max_s": 360, "target_total_s": 720, "max_total_s": 1200}
}
```

## Sources

- Guo, Kim, Rubin (2014), *How video production affects student engagement*, L@S '14 — https://www.cs.rochester.edu/hci/pubs/pdfs/edX-MOOC-video-production-and-engagement_LAS-2014.pdf
- UW–Madison summary of Guo et al. and Pi & Hong — https://kb.wisc.edu/remote-instruction/104241
- Terra Explore TikTok study, *Geoscience Communication* 5, 363 (2022) — https://gc.copernicus.org/articles/5/363/2022/ ; preprint https://egusphere.copernicus.org/preprints/2022/egusphere-2022-494/
- Short, long and segmented learning videos (2024) — https://link.springer.com/article/10.1007/s10758-024-09745-2
- Recommended guidelines for effective MOOCs — https://arxiv.org/pdf/2204.03405
- Monib et al., *Microlearning beyond boundaries*, Heliyon (2024) — https://pubmed.ncbi.nlm.nih.gov/39882484/
- UCSD, video length best practices — https://multimedia.ucsd.edu/best-practices/video-length.html
