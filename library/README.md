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

## Free packs to start `sfx/` (CC0, commercial use OK, no credit needed)

- Kenney: Interface Sounds (100 clicks, snaps, confirmations), UI Audio (50), Impact Sounds, Digital Audio: https://kenney.nl/assets/category:Audio
- Put each pack in its own folder (`sfx/kenney-interface/`, `sfx/kenney-impact/`); folder and file names become search tags.
- Then run `vc library index` (or FINISH INSTALL.bat). `vc library find impact` shows what a cue would pick.
- Freesound: filter by CC0; CC-BY files need a `<file>.licence.json` with `attribution_required` and `credit_line`, which then goes into every description that uses them.
