# Sound library guide

Free recorded sound effects for the lessons (whooshes, transitions, UI clicks, pops, risers, impacts, chimes,
soft ambiences), with the licence and source of every file. The sfx stage picks from here first; Stable Audio 3
makes takes only for a tag the library has nothing fitting for (`SFX_GUIDE.md`).

Code: `pipeline/sound/sfximport.py` (import, credits), `pipeline/sound/sfxlib.py` (index, find, pick),
sources: `pipeline/sound/sfx_sources.json`. Tests: `tests/test_sfx_library.py`.

## Where it lives

The sound library is the owner's `library/sfx` folder (config `library.sound_library`, default `library/sfx`).
It is synced between PCs and never committed (`.gitignore`); some licences forbid sharing the files themselves.

| Folder | What |
|---|---|
| `library/sfx/raw/<pack>` | downloads as they came (zips, a git clone, one folder per web page). Kept so an import can be redone |
| `library/sfx/Sonniss.com-GDC2026-GameAudioBundle*of5/` | a Sonniss part the owner unzipped straight into `library/sfx`: read where it is |
| `library/sfx/packs/<source>/<name>.wav` | the normalised copies the pipeline uses, each with `<name>.wav.licence.json` |
| `library/sfx/generated/` | Stable Audio 3 takes (made by the sfx stage) |
| `library/sfx/CREDITS.md`, `credits.json` | every source in the library, its licence and credit line |

Downloads are never indexed, only their normalised copies, so a raw 250 MB rain recording is never dropped
into a video.

## Commands

```
vc library sources              the packs we know, their licence and whether they are downloaded and imported
vc library import all           normalise every downloaded pack (one file at a time), then credits and the index
vc library import <source>      one pack; --force to redo files already imported
vc library credits              rewrite CREDITS.md and credits.json
vc library index                rebuild the index (.zwork/library-index.json, one per PC)
vc library find whoosh          what a cue tagged whoosh would pick from, best first
```

A checkout without the library (a worktree) can point at the real one in `config/pipeline.local.json`:
`"library": {"sound_library": "{projects}/Video-Creator/library/sfx"}`.

## What the import does to each file

- decodes it (48 kHz WAV read directly; anything else through ffmpeg), cuts leading and trailing silence,
  caps it at 30 s with a fade, keeps at most two channels;
- levels it: the loudest 150 ms at -18 dBFS, peaks at or under -1 dBFS, so every file sits at about the same
  level and the mix's `rel_db` means the same for all of them;
- leaves out a broken file (silent, clipped, or full-scale noise, judged as downloaded);
- stores the harshness numbers (`sfxcheck.harsh_metrics`), so a sound too bright for a tag (a chime) is
  skipped for that tag the same way generated takes are;
- writes the sidecar: `licence`, `licence_url`, `source`, `source_title`, `source_url` (the pack, or the
  file's own page), `attribution_required`, `credit_line`, `conditions`, `original` (its name in the pack),
  `tags`, `seconds`, `loud_db`, `peak_db`, `sync_s` (where the hit lands), `imported` (date).

A pack file without a sidecar is never picked: the owner's library-wide declaration (`library/LICENCE.json`)
covers the owner's own files, not downloaded packs.

## Picking (sfxlib)

Tags come from folder and file names plus the sidecar's `tags`, with synonyms (`swoosh`, `WHSH` and `swish` are
`whoosh`; `ding` and `bell` are `chime`; `ambient` is `ambience`). A sound fits a tag when:

- its length suits the tag (`FIT`: click 0.01-0.8 s, pop 0.02-1 s, whoosh 0.12-2 s, impact 0.05-3 s,
  rise 0.6-6 s, chime 0.12-3.5 s, ambience 4-60 s);
- it is not harsh for that tag (`sfxcheck.harsh_from`);
- it is not a "wrong answer" sound (error, glitch, alarm, laser...) unless the cue asked for one.

- it is not a reverse whoosh unless the cue asks for `reverse` (it swells into the cut instead of across it).

Ranking: a tag word in the file's own name beats one only in its folder; then the source's `priority`
(the Wyzowl kit, made for explainer videos, is 2; UI packs and the ambiences 1); then the path. Each lesson gets
its own order of the best 12, and a file serves one tag per video.

Timing: the sfx stage places a library sound so its loudest moment (`sync_s` in the sidecar, at most 1.5 s in)
lands on the cut or the cue. Generated and built-in sounds keep the old placement (transitions 0.25 s before the
cut).

## Sources (checked 2026-12-20)

Only licences that allow commercial use on YouTube, TikTok and Instagram with no per-use payment.

| Source | Licence | Credit | State |
|---|---|---|---|
| SFX Kit by Wyzowl (320 sounds made for videos) | CC0 | welcome, not required | downloaded (git clone) |
| Kenney Interface Sounds, UI Audio, Impact Sounds, Digital Audio, Casino Audio | CC0 | not required | downloaded |
| OpenGameArt: Robin Lamb UI, Lokif GUI, OwlishMedia Clickety Clips, HaelDB UI | CC0 | not required | downloaded |
| OpenGameArt soft ambiences (morning, park birds/river/wind, crickets, rain gutter, outdoor, wind loop) | CC0 | not required | downloaded 2026-12-20 |
| Sonniss #GameAudioGDC 2026, part 5 | Sonniss bundle licence: royalty-free, commercial, no attribution; never share the files; no AI training | not required | the owner put it in `library/sfx` |

Skipped (allowed licence, but an agent may not or cannot fetch it; the owner can add them by hand into
`library/sfx/raw/` and add a source entry):

- Sonniss GDC 2026 parts 1-4 (most whooshes, UI and designed hits are in these): browser download only (bot check).
- Kenney RPG Audio (page turns, book, cloth) and Music Jingles (stings, success chimes): the download link is
  signed per click ("Continue without donating"), so an agent does not fetch it.
- Freesound CC0: needs a free account (downloads) or an API key.
- Pixabay sound effects: refuses scripts; some uploads are in Content ID, so check each sound's page.
- Mixkit: its terms forbid scripted mass downloads; pick by hand.
- BigSoundBank: one page per sound, not fetched yet.

Rejected: BBC Sound Effects (no commercial use), YouTube Audio Library (YouTube only), Zapsplat (account,
credit on every video), Uppbeat (account, monthly limits), CC-BY-SA packs (share-alike), paid subscriptions.

## Adding a pack

1. Check the licence (skill `licence-check`): commercial use on all three platforms, no per-use payment.
2. Put the download in `library/sfx/raw/<folder>/` (or unzip a Sonniss part into `library/sfx/`).
3. Add an entry to `sfx_sources.json`: `kind` (`zip`, `7z`, `dir`, `wyzowl`), `raw` (path or glob),
   `licence`, `licence_url`, `source_url`, `attribution_required`, `credit_line`, `conditions`, and
   `include` / `skip` name patterns to keep out sounds that don't suit a lesson (horror, weapons, voices).
4. `vc library import <source>`, then `vc library find <tag>` to hear what a cue would pick.

A source with `attribution_required: true` puts its `credit_line` into every video description that uses one
of its files (licence stage, `build/<lang>/licence.json`).
