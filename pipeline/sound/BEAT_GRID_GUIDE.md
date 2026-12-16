# Beat grid guide

Why: an effect 80 ms off the beat sounds like a mistake even when nobody can say why. The music-driven stacks
we studied (December 2026) cut and hit on beats.

## How it works
`sound/beatgrid.py` finds beats in the music bed with:
1. **Beat This!** (CPJKU, MIT code; checkpoint `final0`, runs on CPU) if installed; best accuracy, gives downbeats.
2. **librosa** beat tracking if installed; beats only, every 4th beat used as a downbeat.
3. Neither: no grid, nothing moves.

The result is cached as `<music>.beats.json`. `snap()` moves each effect to the nearest beat within
`window_s`; transitions go to downbeats (bar starts). Word cues stay where their word is.

## Settings (config/pipeline.json → audio.sfx.beat_snap)
| Key | Default | Meaning |
|---|---|---|
| enabled | true | turn snapping on or off |
| window_s | 0.12 | largest move allowed |
| transitions | "downbeat" | "downbeat", "beat" or "off" for transition whooshes |

## Install (only with Joseph's yes, on Firebat)
- `pip install beat-this` (needs torch, already in the pipeline env) or `pip install librosa`.
- Re-check the licence of the Beat This! checkpoint before commercial use.

## Troubleshooting
- Grid looks half or double speed: delete the `.beats.json` and rebuild; or use `transitions: "beat"`.
- Music with no clear beat (ambient pads): snapping does little; that is expected.
