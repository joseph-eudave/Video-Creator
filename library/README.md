# Library — reusable audio and visual material

The pipeline looks here **first** for effects, beds, overlays, LUTs and fonts. Only when nothing fits does it search the web (with licence provenance) or generate something with the configured tools (`config/pipeline.json` → `tools.daw`, `engines.music`).

## Layout

| Folder | What goes in it |
|---|---|
| `sfx/` | Sound effects: whooshes, clicks, risers, impacts, UI sounds |
| `music/` | Finished beds and stingers (your own FL / SoundCraft exports, or cleared tracks) |
| `ir/` | Impulse responses for reverb (CC0 / CC-BY only) |
| `vfx/` | Overlays, transitions, textures, particles (video with alpha, or image sequences) |
| `luts/` | Colour LUTs (.cube) |
| `fonts/` | Fonts (OFL / Apache only) |
| `presets/` | DAW and plugin presets, Manim style presets |
| `brand/` | Logo, audio logo, intro/outro once the brand is set |

## Licence

**Everything in `library/` is royalty-free** (owner's declaration, 2026-12-06, recorded in `library/LICENCE.json`). The licence gate accepts any file under this folder on that basis.

Add a per-file `<file>.licence.json` only when a source asks for credit; its `credit_line` then goes into the video description:

```json
{"licence": "CC-BY-4.0", "source_url": "https://…", "attribution_required": true, "credit_line": "Sound by …", "tags": ["whoosh"]}
```

Generated one-shots (Stable Audio 3 Small SFX) are written to `sfx/generated/` with their prompt and seed, so they can be reused.

The library index (`.zwork/library-index.json`, one per PC, not in git) is rebuilt automatically (M4): it lists every file with its tags, duration, loudness and licence, so the agent can search it.

## Sound library (`sfx/`)

Free recorded packs (CC0, Kenney, OpenGameArt, Wyzowl, Sonniss) are downloaded into `sfx/raw/` and normalised by
`vc library import all` into `sfx/packs/<source>/`, each file with a `.licence.json` (licence, source, credit).
A Sonniss part can be unzipped straight into `sfx/`. `sfx/CREDITS.md` lists every source. None of it goes into
git. The sfx stage picks a fitting library sound first and generates with Stable Audio 3 only when nothing fits.
Guide: `pipeline/sound/SFX_LIBRARY_GUIDE.md`. `vc library find impact` shows what a cue would pick.
