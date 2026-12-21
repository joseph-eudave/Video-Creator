# Sound effects guide

How Video-Creator picks and makes sound effects, and how to change it safely.
Short version for an agent: read `SFX_STEP_CARD.md` and follow it.

## What the sfx stage does

1. It lists every place a sound plays in a lesson:
   - a **transition** at each beat change (`audio.sfx.transitions`, default `whoosh`);
   - every **cue** the script asks for (`"sfx": "impact"`, `["pop", "rise"]` or `{"tag": "rise", "at": "end"}`).
2. For each tag it gathers a **pool** of different sounds, library first (`audio.sfx.sources: library`):
   - **recorded library** sounds that fit the tag: the free packs in `library/sfx/packs/` (guide
     `SFX_LIBRARY_GUIDE.md`) and the owner's own files in `library/sfx/`. "Fit" means the right length for the
     tag, not harsh for it (the same check as generated takes) and not a "wrong answer" sound
     (`sfxlib.fits`); `vc library find <tag>` shows what a cue would pick. Each lesson gets its own order;
   - **generated takes** from Stable Audio 3 (below), only for a tag the library has nothing fitting for;
   - when there is neither, the **built-in** procedural sound (`pipeline/sound/sfx.py`).
3. It gives every occurrence its **own file**. When a video needs more sounds than the pool has, it makes
   **small variations** (`pipeline/sound/variety.py`): pitch up to ±0.8 semitone, level up to ±1.5 dB,
   a gentle brighter/darker tilt. Two sounds in a row never come from the same source.
4. It writes `build/<lang>/sfx.json` (`path`, `at_s`, `rel_db`, `tag`, `why`). The mix stage plays them.

The log line at the end says how many sounds and how many **different files**:
`sfx: 12 (pop, rise, whoosh), 12 different files`. If the two numbers differ, variety is off.

## The generator

Stable Audio 3 Small-SFX (`engines.fx.generate.stable-audio-3-small-sfx`, script `pipeline/engines/sa3_sfx.py`):
44.1 kHz stereo, well under 1 s a take, about 2-3 GB of VRAM, Stability AI Community License (opted in 2026-12-06).

Why Stable Audio 3: in public side-by-side tests its sounds were preferred more often than MOSS-SoundEffect
v2, and it is far faster and lighter (comparison: `video-creator-sfx-test/COMPARISON.md`). The owner picked
it on 2026-12-15, and MOSS was removed from Video-Creator on 2026-12-16.

A tag the generator could not make uses the library or the built-in sound. A missing venv or a crash never
stops the build. (The code can try a second engine listed in `generate.fallback` with its own `script`;
none is set.)

Takes are kept in `library/sfx/generated/<tag>-<hash>.wav` with a `.licence.json` beside each one. The hash
includes the seed, and the seed comes from the lesson id, so rebuilding a lesson reuses its takes and
another lesson gets new ones. Variations go in `build/<lang>/sfx/` with a copy of the source's licence file.

### Settings (in `config/pipeline.json`, or `config/pipeline.local.json` for one PC)

| Key | Meaning |
|---|---|
| `audio.sfx.transitions` | tag for beat changes: `whoosh`, `rise`, `click`, `pop`, `impact` or `none` |
| `audio.sfx.rel_db` | level of transitions against the voice (cues are 3 dB louder) |
| `audio.sfx.tag_db.<tag>` | a level trim in dB for one tag, on top of `rel_db` (`chime: -3`: a chime rings on, so it sits lower) |
| `audio.sfx.variety` | `true` (default): every occurrence its own file. `false`: one sound per tag, as before |
| `audio.sfx.sources` | `library` (default since 2026-12-20: library first, the generator only for tags with no fitting library sound), `both` (library and generated mixed), `generated` (generator first) |
| `...generate.default` | the generator (`stable-audio-3-small-sfx`) |
| `<engine>.takes` | most takes per tag per lesson (default 4); more occurrences use variations |
| `<engine>.fresh_seeds` | `true`: new seeds per lesson. `false`: one fixed take per tag (the old way) |
| `<engine>.prompts.<tag>` | one prompt or a list; takes rotate through the list |
| `<engine>.seconds.<tag>` | length of a take. Stable Audio 3 is always asked for whole seconds (at least 1) and the take is trimmed to this length: at other lengths it returns full-scale noise (`sound/sfxcheck.py`) |
| `<engine>.steps`, `cfg_scale`, `negative` | sampler settings (Stable Audio 3: 8 steps, cfg 1.0). At cfg 1.0 the model skips guidance, so `negative` has no effect. Keep cfg at 1.0: this distilled model clips at 1.5 to 3.0 (tested 2026-12-20) |
| `<engine>.credit_in_description` | `true` adds "Powered by Stability AI" to every video description |

Never write these from code: the owner edits `config/pipeline.json` (or the local file) by hand.

### Writing prompts

- Describe one short event: the source, the motion, the space. "a fast cloth swish whoosh, close and dry".
- Pitch and tone words steer the sound; there is no working negative prompt at cfg 1.0. "bright" pushed chimes
  up to 8-13 kHz on some seeds (harsh). "warm mid tone", "soft", "music box" kept them near 2 kHz on every seed.
- Give each tag two or three prompts that sound different but do the same job (a list).
- Try a prompt before you put it in the config: `vc sfx whoosh --prompt "..." --takes 4`, then listen.

## Licence and credit

- Every generated take has a sidecar: `licence`, `commercial_ok`, `source_url`, `engine`, `model`,
  `prompt`, `seed`, `tags`, and for Stable Audio the `conditions` and `credit_line`.
- The licence stage reads that sidecar (also for variations in the build folder). A generated file with no
  sidecar is blocked. `stable-audio-community` is allowed by `pipeline/licence.py` (owner opt-in, 2026-12-06).
- Stability's licence asks for "Powered by Stability AI" on a related public page. That goes on the
  sinwav.es about page (`SINWAVES_CREDIT.md`). It goes in video descriptions only when
  `credit_in_description` is `true`.
- Conditions the owner keeps: yearly revenue under US$1M, a free registration with Stability for
  commercial use (stability.ai/community-license), no training of other foundation models on the outputs.

## Setup on a Windows PC (once)

The weights are gated: the owner opens https://huggingface.co/stabilityai/stable-audio-3-small-sfx,
accepts the terms, and logs in with **his own** token. An agent never accepts terms or types a token.

```powershell
cd <projects>
git clone https://github.com/Stability-AI/stable-audio-3 stable-audio-3
py -3.12 -m venv stable-audio-3\.venv
stable-audio-3\.venv\Scripts\python -m pip install torch==2.7.1 torchaudio==2.7.1 --index-url https://download.pytorch.org/whl/cu128
stable-audio-3\.venv\Scripts\python -m pip install -e stable-audio-3
stable-audio-3\.venv\Scripts\hf auth login          # the owner pastes his token
```

`<projects>` is the folder in `paths.projects` (the config path is `{projects}/stable-audio-3/.venv/Scripts/python.exe`).
Then from the Video-Creator folder: `vc sfx whoosh --takes 4`. The first run downloads the model.

## When something is wrong

| You see | Do this |
|---|---|
| `python not found at ...` | the venv is missing or `paths.projects` points elsewhere; run the setup |
| `401` / `gated repo` in the log | the owner has not accepted the terms or not logged in on this PC |
| `failed (CUDA error: out of memory)` | another GPU job is running; the build used the library or built-in sounds. Rebuild later |
| `N different files` lower than the count | `audio.sfx.variety` is `false` |
| a take sounds wrong | delete that `.wav` and its `.licence.json` in `library/sfx/generated/` and rebuild the lesson's sfx stage, or change the prompt |
| `is unusable (clipped ...)` or `(full-scale noise ...)` | the take was noise, the failure Stable Audio 3 shows at lengths it was not trained on. It is not used; a cached one is made again on the next build. If every take of a tag fails, the library or built-in sound plays |
| `is unusable (harsh highs ...)` or `(piercing ringing tone ...)` | a clean take with too much energy above 8 kHz (over 45 %, over 15 % for `chime`) or one tone above 6 kHz holding over 5 % of the energy (`sfxcheck.harsh`). It is made again with another seed; if every try is only harsh, the last one gets a gentle 7 kHz low-pass and is kept when that fixes it. A cached harsh take is made again. Many of these for one tag: change its prompt (pitch words) |
| the same library file every time | add more files with that tag (`SFX_LIBRARY_GUIDE.md`), or set `sources` to `both` |
| `sfx: whoosh: 0 library sound(s)` or a tag always generated | nothing in the library fits that tag: `vc library find <tag>` lists candidates; import a pack (`vc library import all`) or check the index (`vc library index`) |

## Tests

`tests/test_sfx_variety.py`, `tests/test_sfx_noise.py` (noise check, whole-second lengths, broken cached takes made again), `tests/test_sfx_harsh.py` (harsh highs, ringing tone, soften, harsh cached takes made again) and the "generated SFX" part of `tests/test_audio_engines.py`. They need no
GPU, network or model: a fake engine writes small WAV files.
