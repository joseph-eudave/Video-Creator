# 12 — Reference Shorts: what makes them work (Stupy Doo, ES)

**Run date:** 2026-12-14 · **Status:** complete first study. Sources: frame-by-frame viewing (1 fps contact sheets of
both videos, 8 fps sheets of the first 3 s, full-resolution stills), word-timed Whisper transcripts, OCR text
tracking every 0.2 s, cut detection, motion/colour/loudness/pitch measurements, yt-dlp metadata, B's replay heatmap,
and a sample of 14 of the channel's Shorts. The measured figures are in "Measured" below.
We study these videos and don't copy them. Media is kept only in `D:\projects\video-watch\media\`, for local analysis,
and must not be published or committed.

| | A | B |
|---|---|---|
| URL | youtube.com/shorts/wjdvpNX7ZzY | youtube.com/watch?v=uGmE_se0El4 |
| Title | La prueba del plástico antes de pintar tu casa | El agua caliente se congela antes que la fría |
| Length / format | 75.6 s, 1080×1920, 60 fps | 170.4 s, 608×1080 (served), 30 fps |
| Posted / views | 2026-12-13 / 20.7k views, 1.5k likes (7.2 %), 51 comments | 2026-10-15 / 155.7k views, 9.2k likes (5.9 %), 152 comments |
| Style | Stylised 3D/illustrated "process" animation | 2D motion-graphics explainer (kinetic type + diagrams) |

Channel: @Stupy_Doo, 462k subs. An old Spanish gaming/tutorial channel (Terraria, Sony Vegas) that pivoted to
animated explainer Shorts in ES and EN. It posts about 4–5 Shorts a day. The description sells a course
("Mi curso para hacer videos como este").

## Tooling used (for repeat runs)

- **claude-real-video** (github.com/HUANGCHIHHUNGLeo/claude-real-video, MIT, v2.1.0, 2.4k★). I read the code before
  running it. It calls ffmpeg/ffprobe/yt-dlp through argument lists only (no shell), touches network only through
  yt-dlp, a Douyin-only fallback and an optional speaker-model download, uses cookies only when passed explicitly,
  and has no telemetry. It produces scene-aware, deduplicated frames, a Whisper transcript, contact grids and a
  `MANIFEST.txt` that fences the transcript as untrusted. Verdict: good "let the model watch" front end.
- It does **not** measure text timing/position, cut lists, loudness or pitch, so a companion script does that
  (`analyze.py`: PySceneDetect cuts, RapidOCR every 0.2 s merged into text events with box and size, faster-whisper
  word timestamps, librosa onsets/beats/pyin pitch, EBU R128, k-means palettes, motion energy).
- Everything lives in its own venv at `D:\projects\video-watch\.venv` (Python 3.12), outside Video-Creator.
  Whisper runs CPU-only so it doesn't compete with GPU renders.
- YouTube rate limits: requesting subtitles caused HTTP 429, and then a "confirm you're not a bot" check on the
  second video. Retrying without `--write-subs` and with `--sleep-requests 2` worked. Don't use browser cookies.
- vidIQ (connected) has `vidiq_video_watch`, but it costs credits, so it wasn't used without the owner's OK.

---

## Video A — "La prueba del plástico" (house-painting process, 75.6 s)

### Timestamped observations
| t (s) | What happens |
|---|---|
| 0.0–0.6 | **Hook = the finished result.** A two-tone façade (charcoal + sand) at golden hour, warm window glow, wall lamps lit, wood slats. Gentle push-in. No text. The brand is built into the scene as signage ("Stupy Doo" above the door). |
| 0.6–1.1 | The lights switch off and sparkle stars pop over details: "the magic is about to be undone". |
| 1.1–1.9 | **Rewind:** the façade un-paints in patches back to raw grey plaster. The whole transformation runs backwards in under a second, setting up the loop "how do we get back there?". |
| 1.9–3.2 | Camera dives toward the door; rollers lean on the wall; sand-colour primer stripes appear. The process starts by 3 s. |
| 4–11 | Macro: blisters/bubbles bloom on the sand wall (the problem: paint over damp plaster blisters). The drops grow, then pop. |
| 12–21 | Fix: a plastic square taped to the wall (ASTM D4263 sheet test). Condensation shows under it, so it's not ready; it gets re-tested. |
| 23–24 | **First text:** "prueba del plástico". Lowercase, heavy rounded sans, black with white outline and soft shadow, upper third (about y = 12 %), about 4 % of frame height. It holds about 2 s. |
| 27–33 | Wide shots: the house gets its base colour, then the charcoal block. |
| 34–48 | Macro: the tape line, the knife cut, the peel, then a jagged bleed edge (the problem) vs the sealed edge (the fix). |
| 50–51 | **Second text:** "cinta sellada", same style, top-left. |
| 52–61 | Assembly: grey block, wood slats, lights; a sample board shows roller nap vs texture. |
| 62–66 | Macro of the textured finish. |
| 66–75 | Return to the hero shot, same framing as frame 0. **At 73 s a fake desktop pop-up** (window chrome, 😲 emoji, "Stupy Doo", blue button "stupydoo.com.mx", a cursor clicks it) at the top centre, about 15 % of the width, for about 2 s. The **last frame matches the first frame: a seamless loop.** |

### What makes it work
- **Before/after hook in reverse**: the payoff is shown first, then taken away. The viewer stays to see it rebuilt.
  It's the "satisfying process" genre (renovation and assembly) with zero people, zero faces and zero voice-to-camera.
- **Problem → fix pairs in macro**: each step shows the failure first (blisters, a bleeding tape edge), then the
  fix. That creates micro-tension every 10–15 s.
- **Almost no on-screen text**: two keyword stickers in 75 s. They name the technique you'd search for later.
  The picture carries the meaning; the narration (pending transcript) carries the rest.
- **Loop**: frame 75 = frame 0. Rewatches inflate watch time on Shorts.
- **Sources in the description** (ASTM, Sherwin-Williams, Comex, Benjamin Moore) give authority at no screen cost.
  The description ends with a comment prompt ("¿De qué colores vas a pintar la tuya?").
- **Palette**: warm cream/sand, charcoal and natural wood, with a blue sky only on the "done" shots. Golden-hour
  lighting = finished; flat daylight = work in progress. Lighting carries the story state.

---

## Video B — "El agua caliente se congela antes" (Mpemba effect, 170 s)

### Timestamped observations
| t (s) | What happens |
|---|---|
| 0.0 | Frame 0 already shows the two glasses (hot orange vs cold blue) with HUD labels "■ CALIENTE 70 °C" and "■ FRÍA 20 °C" in monospace. The background is near-black. There is no empty frame. |
| 0.3–1.6 | **Claim headline types in word by word**, top-centre, all caps, heavy grotesque, white: "EL AGUA CALIENTE / SE CONGELA **ANTES**". The key word is in orange. Each word slides up and fades in about 0.12 s apart. Headline cap height ≈ 2.5 % of frame height; it spans about 85 % of the width. |
| 2.2–4 | Ice crystals grow in the hot glass, labelled "HIELO" in a yellow-outlined mono tag with a leader line; the cold glass gets "SIGUE LÍQUIDA". The claim is shown working before it's explained. |
| 3–4 | Small yellow subline: "¿SUENA A MENTIRA?" (an open loop). |
| 5–7 | **Authority + scale**: "ARISTÓTELES LO ESCRIBIÓ HACE" with an odometer counter rolling 0 → 2.300 (years). |
| 8–10 | "LOS CIENTÍFICOS TODAVÍA DISCUTEN" → "¿ES VERDAD?", with the letters bouncing on a staircase. Background texture: cracked-ice line art. |
| 11–23 | Common-sense model: thermometer bars, "LE FALTAN 70 °C / 20 °C", "LO LÓGICO: GANA LA FRÍA". Then the question "¿CUÁL SE CONGELA PRIMERO?" in neon yellow-green. |
| 24–27 | **Promise / structure**: "3 RAZONES por las que el agua caliente podría ganar". A **3-step progress pill bar appears at the top**: "1 · LA CORRIENTE | 2 · EL VAPOR | 3 · BAJO CERO". The active pill is neon-filled and stays on screen for the next 40 s. |
| 28–36 | Reason 1 (convection): the glass zooms to full frame; arrows "SUBE LO MÁS CALIENTE / BAJA LO MÁS FRÍO"; "SUPERFICIE"; "POR AQUÍ SE PIERDE MÁS CALOR". The temperature readout counts down live (52 → 30 °C). |
| 36–41 | Reason 2 (evaporation): steam, "VAPOR: AGUA QUE SE VA AL AIRE", the level drops, "MENOS AGUA" in bouncing letters. |
| 42–53 | Reason 3 (supercooling): "NO SIEMPRE SE CONGELA A 0 °C", "PARA VOLVERSE HIELO NECESITA UN PUNTO DE PARTIDA", "UNA MOTA DE POLVO", "UNA RAYA EN EL VASO", then "LÍQUIDA BAJO CERO" (−4 °C). |
| 54–66 | Evidence 1995 (Auerbach): bars show hot freezes at −1 °C while cold stays liquid at −6 °C. Then a full-frame halftone close-up, "EL VASO CALIENTE SE VUELVE HIELO PRIMERO" (the payoff of the 3 reasons). **The heatmap dips to ~0 at 58–65 s**: little rewatching here. |
| 67–99 | **Act 2: palette flip to cream/paper**, story mode. Year counter 1900 → 1963, "TANZANIA" rubber stamp, name card "ERASTO MPEMBA · ESTUDIANTE", hot ice-cream mix in the freezer; "«ESO NO PUEDE PASAR»" (the teacher); "JA JA JA" scattered kinetic laughter; "DENIS OSBORNE · FÍSICO"; lab test "LE SALIÓ LO MISMO"; "PUBLICADO" stamp on a 1969 paper card. |
| 99–129 | Back to dark: "2016 · INGLATERRA · BURRIDGE Y LINDEN": thermometers, a live-drawn cooling-curve chart, "LA CALIENTE **NUNCA** LLEGÓ PRIMERO" (the twist against the claim); "¿POR QUÉ OTROS LA VEÍAN GANAR?" → thermometer height changes the winner, "CAMBIA DE GANADOR". |
| 130–152 | "2020 · CANADÁ · KUMAR Y BECHHOEFER": a 1 µm glass bead held by a laser (navy background), "CALIENTE = TIEMBLA MÁS", progress bars "TIEMPO PARA CALMARSE", "**SÍ PUEDE PASAR**" in big neon. |
| 152–160 | Scoreboard recap: "ARISTÓTELES sí / MPEMBA, CON SU HELADO sí / INGLATERRA, CON TERMÓMETROS NO / CANADÁ, CON UNA ESFERITA SÍ PASÓ". |
| 160–170 | CTA: "¿SE CONGELA ANTES EL AGUA CALIENTE?" → "HAZ LA PRUEBA EN TU CASA" → "CUÉNTANOS EN LOS COMENTARIOS: ¿CUÁL SE CONGELÓ PRIMERO?" with "?" over both glasses. **The final frame matches frame 0 (two glasses, 70/20 °C), so it loops.** **The heatmap peaks at 1.0 in the last 3 s** (the loop and end-replays). |

### What makes it work
- **Counter-intuitive claim as the title and the first words**, already visualised on frame 0. Ice forming in the
  hot glass at 2 s is the "prove it" moment. No intro, no logo, no greeting.
- **Stacked open loops**: "¿suena a mentira?" → "los científicos todavía discuten" → "¿cuál primero?" → "3 razones" →
  the twist ("nunca llegó primero") → resolution ("sí puede pasar") → the question goes back to the viewer.
- **Visible structure**: the 3-pill progress bar tells the viewer how much is left. Each reason is a chapter.
- **Evidence as a timeline of characters** (Aristotle, Mpemba, Osborne, Burridge & Linden, Kumar & Bechhoefer), with
  dates and places in mono "1995 · DAVID AUERBACH, FÍSICO". Then a scoreboard that settles it, and citations in
  the description. It is honest about the counter-evidence, and that raises trust and comments.
- **Act-break palette change** (dark → cream for the history story → dark → navy for the micro-lab) resets attention
  around 67 s and 130 s without a hard "chapter" card.
- **One persistent visual metaphor** (two glasses, orange vs blue) for 170 s. Every number is anchored to it with
  HUD labels; the colours are semantic (orange = hot = "caliente" in text; blue/lilac = cold/"tibio").
- **Kinetic typography as the "caption"**: there are no subtitles. Instead, a 2–6 word headline per beat in heavy
  caps with one coloured keyword, plus small mono annotations. Text changes about every 2–4 s.
- **Design system**: near-black #0f0f12-ish, hot orange-red, electric blue, neon yellow-green accent (#d4ff3a-ish),
  off-white text; halftone dot fills and halftone drop shadows (a print/riso feel); cracked-ice line art in the
  background; a mono font for data, a heavy grotesque for claims. Animations: word-stagger slide-up, odometer digit
  roll, bouncing letter "staircase", stamp slam, chart line draw-on, scramble/typewriter for mono labels (a cursor
  block "█" while typing).

---

## Channel-level evidence (why they spread)
Sample of 14 Shorts posted 2026-12-10…13 (views at time of fetch):
whv_xOz9PAY "Deja de poner el comedor en medio de la sala" 800k · UXuZszLw8WU "Tu Switch 2 es la Game Boy número 21" 729k ·
j9r4qBJ6hic "…lo peor que puedes hacer es conectar la resistencia antes de…" 414k · 1BsxwjJB6e4 "Abajo de tu casa no hay un río" 218k ·
RCYFTSQ1r2o 185k · NmKxRaL2zEM "Hice una RTX 5090 con madera" 154k · Syvp8AaBsao 130k · FtOoO80hJkY 94k · S-eVzTaPwxc 67k ·
X5nJxGTL6C4 58k · b8n6bLFhDFQ 55k · AhU3cYDnZrw 33k · RkNtkQhWQp4 31k · HKP5v9FKP8Y "(pieza por pieza)" 31k.
Median ≈ 112k; durations 63–150 s (most 118–150 s). Like rates 4–8 %.

- A (20.7k on day 1) sits in the lower half of the sample, so it is not an outlier yet. B (156k) is about the
  channel median. "Viral" here is a **system**: volume (4–5 posts a day), formula titles and one house style, with
  some posts breaking out (5–7× the median).
- **Title formulas** that recur and top the sample: "Deja de [common habit]" (corrective), "Lo peor que puedes hacer
  es…", "Tu [everyday object] es/tiene [surprising fact]", "Esa [thing] no es de adorno / no son de adorno",
  "Abajo de tu casa no hay…" (myth-bust), "(pieza por pieza)". Second person, an everyday object, a correction or
  a surprise. The weakest in the sample are the neutral "pieza por pieza" and "a ritmo" titles.
- Longer Shorts (2–2.5 min) are the norm. Retention is carried by structure (chapters, open loops, loop ending),
  not by brevity.

## Measured (automated, `D:\projects\video-watch\analysis\m-A|m-B\metrics.json`)

| Measure | A (plástico) | B (Mpemba) | Note |
|---|---|---|---|
| First spoken word | 0.00 s | 0.00 s | No intro, no music lead-in. |
| Words / speaking rate | 266 words, **214 wpm** | 482 words, **173 wpm** | Fast. A is a dense how-to; B slows for numbers and names. |
| Pauses > 0.35 s | 6, all 0.38–0.86 s | 32, all 0.36–0.88 s | Pauses fall only at sentence ends; none longer than 0.9 s. |
| Sentence length | ~15 words per segment | ~9.5 words per segment | B uses short declaratives and one-line questions. |
| Hard cuts (PySceneDetect content27 / adaptive) | **0 / 0** | **2 / 2** (66.1 s, 99.1 s = the act breaks) | Both are effectively "one take": every change is a camera move, a morph or an element transition. Shot-length stats are meaningless; motion is the pacing signal. |
| Motion energy (mean abs frame diff at 2 fps, median / p90) | 13.1 / 65.6 | 3.2 / 13.6 | A's camera never stops (constant dolly/push-in). B's camera is mostly locked; elements move inside the frame and big moves mark act breaks (10, 28, 36, 41, 54, 66–68, 78, 82, 93, 97–99 s). |
| Brightness (luma 0–255, median) | 156 (bright, warm, b* +7) | 36 (dark; p90 227 in the cream act) | B's palette is about 58 % near-black, 15 % cream (act 2), 7 % navy, with orange about 2 % of pixels: a small area of accent colour carries the meaning. |
| Saturation (median) | 51 | 78 | |
| Integrated loudness / LRA / true peak | −17.4 LUFS / **2.1 LU** / −2.2 dBTP | −16.2 LUFS / **2.0 LU** / −4.2 dBTP | Very dense, "radio" compression; no silence over 0.25 s anywhere (there is always a bed). Slightly under YouTube's −14 LUFS reference, so they play a bit quieter than loud uploads. |
| Voice pitch (pyin on the full mix) | median 175 Hz, p10–p90 74–259 Hz | median 184 Hz, p10–p90 74–271 Hz | The range is inflated by the music bed (the p10 values are probably bass). It suggests the same narrator voice on both, mid register and lively. Confirm by ear before using this as a target. |
| On-screen text events (OCR, ≥ 0.4 s) | **2 stickers** + brand signage + the CTA URL | **311** events; 5–26 words visible at almost any second | Opposite strategies: A lets the picture talk; B's text is the picture. |
| Text height (bbox, fraction of frame height) | stickers 0.048–0.058 | headlines 0.037–0.043, mono labels 0.018–0.028, big numbers / "3 RAZONES" 0.07 | B headlines sit at y 0.06–0.14 (top band); the bottom 30 % is mostly free (36 of 311 events). |
| Headline vs voice sync (B, 58 matched words) | — | **median 0.0 s**, IQR −0.26…+0.48 s | Each headline word appears as it is spoken (OCR picks it up once readable, so the true onset is a few frames earlier). Kinetic type is word-synced, not sentence-synced. |

**Script structure, A (how-to, 15 sentences):** consequence-first hook ("Si a esta casa recién aplanada la pintas luego
luego, en una semana se te llena de ampollas", 0–5.4 s) → cause (5.6 s) → fix 1 + its name ("Esa es la prueba del
plástico", 23 s) → twist/new problem ("hasta que pintas de gris oscuro…", 28 s) → fix 2 + its name ("Esa es la cinta
sellada", 50 s) → bonus tip (roller nap, 58 s) → payoff ("ya puedes pintar de dos colores la fachada de tu casa", 66 s) →
course CTA (70–75 s: "si quieres que te enseñe a hacer videos de calidad con **inteligencia artificial**…"). The
channel says outright that the videos are AI-made. Colloquial Mexican Spanish ("luego luego", "chueca", "nomás"),
always "tú", conditionals "si… entonces…". The two on-screen stickers are exactly the two named techniques, timed
to the sentence that names them.

**Script structure, B (myth-check, 51 segments):** claim (0–3.3 s) → "suena a mentira" + authority with a number
(Aristotle, 2,300 years) + controversy ("los científicos todavía discuten") at 3.4–10.7 s → setup (two glasses) →
common-sense prediction → **direct question to the viewer** (21.7 s: "¿Tú cuál crees que se congela primero?") → promise
"tres razones" (23.9 s) → reason 1/2/3 (27–53 s) → evidence that it can happen (1995) → origin story (1963–1969) →
counter-evidence (2016) → why people disagree (measurement) → new evidence (2020) → honest conclusion ("Lo que nadie ha
probado bien es que el agua caliente gane en tu congelador") → four-line recap → the question again → at-home test +
comment prompt. The last spoken line returns to the opening question over the opening frame: a loop in both script
and picture.

**Tool notes:** claude-real-video completed on both (outputs in `analysis\crv-A`, `crv-B`, including `viewer.html` and
3×3 grids). Its scene-aware frame sampling is built for cut-based video, so on these near-cutless animations it
keeps few frames. Fixed-rate 1 fps sheets + 8 fps hook sheets (ffmpeg `tile`) were what made the frame-level reading
possible. RapidOCR drops spaces on heavy display type ("ELAGUACALIENTE"), which is fine for timing but not for wording.
Wording was checked against the stills.

## Patterns (both videos)
1. **Frame 0 is content.** The subject and the claim are visible at t = 0; the full premise is understood by ~1.5 s.
2. **Show the payoff first** (A: the finished house; B: ice in the hot glass), then explain how.
3. **Problem → fix / claim → evidence beats every 5–15 s**, each with a visual change (zoom-in, macro, palette, new prop).
4. **Sparse, purposeful text**: either keyword stickers (A) or kinetic headlines (B). Never full-sentence subtitles.
   One accent-coloured keyword per line.
5. **Seamless loop**: the last frame equals the first.
6. **Comment prompt tied to the content** ("¿cuál se congeló primero?", "¿de qué colores…?"), plus sources in the description.
7. **Brand inside the world** (signage on the house) or not at all; the CTA is a tiny 2 s pop-up near the end.
8. **Colour semantics** stay consistent for the whole video (hot/cold, done/in progress).

## Ideas for Video-Creator (Sinwave, audio/music lessons)
1. **Shorts hook rule in the brain** (`brain/` prompts + `visuals/beats.py` rule check): beat 0 must be the
   claim or payoff visual at t = 0, with no title card. The first sentence must be a counter-intuitive or
   corrective claim. Add an eval case in `evals/golden.json` that fails scripts opening with "Hoy vamos a…"/"In this video…".
2. **Loop-close beat**: a `b_loop` / end-state rule. The final beat restates the question over the opening frame's
   layout, so the last frame ≈ the first frame. Check it in `qa` by comparing the first and last frames (SSIM).
3. **Chapter pill bar** as a DSL beat (`b_progress` with N labelled steps, active step in the accent colour), shown
   for list-structured lessons ("3 razones"). It fits Manim easily.
4. **Kinetic headline beat** (`b_headline`): 2–6 words, word-staggered slide-up (about 0.12 s per word), one
   highlighted keyword, top 8–12 % safe area; plus `b_tag` mono callouts with leader lines and typewriter reveal.
   Timing comes from word timestamps (the voice stage already has them, or force-align).
5. **Odometer number beat** (`b_counter`) for numbers like Hz, dB, years and sample rates: digits roll on
   Manim `DecimalNumber` with a per-digit slot effect.
6. **Semantic colour pairs** in the lesson palette (e.g. "low freq = warm / high freq = cool", "dry vs wet"), declared
   once per lesson and enforced by the visuals stage, plus one neon accent reserved for the answer.
7. **Act-break palette flip** at about 40 % and 75 % of a longer Short (dark → paper for history/story segments, e.g.
   "who invented the compressor").
8. **Evidence scoreboard** for myth-busting lessons ("does 432 Hz sound better?"): a characters-with-dates timeline,
   then a yes/no tally. Sources go in the description via `publish/` (already have fact-check refs from `brain/facts.py`).
9. **Title templates** for `publish/`: "Deja de [hábito]", "Lo peor que puedes hacer con [objeto]…",
   "Tu [plugin/aparato] tiene [dato sorprendente]", "[cosa] no es de adorno". EN equivalents: "Stop …",
   "The worst thing you can do…", "That … isn't decoration". Score them with `vc eval`.
10. **Text budget**: cap on-screen words per second and use stickers for technique names (searchable terms), not
    full subtitles. Add a QA metric for text density from the OCR approach used here.
11. **Comment prompt** written by the brain, tied to an at-home test ("try it on your headphones and tell me which
    one sounds louder").
12. **Reference-watch tool for the team**: keep `D:\projects\video-watch` (crv + analyze.py) as a
    "study a reference" flow; consider a `research` skill that runs it on any URL and writes this kind of report.

### Ideas added after the measurements
13. **Pace targets for the `pace` stage** (Shorts): first word at 0.0 s; 170–215 wpm; inter-sentence pauses
    0.35–0.9 s and nothing longer; loudness about −16 LUFS integrated with LRA ≤ 3 LU, and a continuous bed (no
    silence > 0.25 s). Compare with what Sinwave renders today before adopting; these are references, not rules.
14. **Word-synced kinetic type**: each headline word lands within ±0.3 s of its spoken word (B's median offset
    is 0.0 s). Video-Creator's timing stage already knows word times, so `b_headline` should take them rather than
    sentence boundaries.
15. **Cutless pacing**: neither video relies on hard cuts. Pacing comes from (A) a camera that never stops moving
    and (B) a locked camera with element-level animation and a big camera move only at act breaks. Manim/Blender
    beats can follow this: keep a slow continuous camera drift on every beat (A-style) or animate inside a fixed
    frame and reserve camera moves for section changes (B-style). Pick one per lesson.
16. **Script templates for the brain** (both measured above): *how-to* = consequence hook → cause → fix + named
    technique → twist → fix 2 + name → bonus → payoff → CTA; *myth-check* = claim → "sounds false" + authority
    number + controversy → setup → common-sense guess → ask the viewer → "N reasons" → reasons → evidence for →
    origin story → evidence against → why they disagree → new evidence → honest verdict → recap tally → the
    question again + at-home test. Both fit audio topics (e.g. "louder masters sell more", "you can't hear above
    16 kHz", "432 Hz").
17. **Named-technique stickers** (A-style) are cheap and probably work well for Sinwave: on-screen text only when the
    narration names a technique ("sidechain", "gain staging"), lowercase sticker style, upper 10–15 % of the frame,
    about 5 % of frame height, held about 2 s.

### Open questions / limits
- Voice: the pitch figures come from the full mix. Separating the voice (e.g. with the sibling `demixer` project)
  would give clean figures, and nobody has listened to the audio yet to judge character, gender or accent by ear.
- Music and SFX: beat/onset tracking on a mix with nonstop narration isn't reliable (librosa reports 129/117 bpm), so
  the music genre and SFX placement still need a stem split or a listen.
- Retention data exists only for B (the "most replayed" heatmap, not a retention curve).
- Channel stats come from 14 Shorts that were 1–4 days old; they show the channel's typical range, not lifetime
  performance.

## Files
- Tools: `D:\projects\video-watch\.venv` (claude-real-video 2.1.0 editable from `claude-real-video\`, yt-dlp 2026.12.12,
  faster-whisper 1.2.1, scenedetect 0.7.4, librosa 1.0.1, rapidocr-onnxruntime 1.4.4), `D:\projects\video-watch\analyze.py`.
- Analysis: `D:\projects\video-watch\analysis\` (sheets, stills, crv outputs, metrics.json, channel samples).
- Media (local analysis only, do not publish or commit): `D:\projects\video-watch\media\A|B\`.
