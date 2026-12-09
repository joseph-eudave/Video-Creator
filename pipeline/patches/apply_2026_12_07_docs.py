"""Append the overnight 2026-12-07 work to HANDOFF.md and plan/roadmap.md (append-only, runs once)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MARK = "<!-- overnight-2026-12-07 -->"

HANDOFF = MARK + """
## 2026-12-07 (overnight, built in the cloud while the PC was off; installed with INSTALL.bat)

- **Audio lessons:** `pipeline/sound/recipe.py` renders sound recipes (osc, noise, chord, additive, FM, file; envelope; filters,
  ladder, distortion, compressor, limiter, chorus, phaser, delay, reverb, bitcrush, tremolo, pan; [start, end] automation;
  dry-then-wet). Segment field `demo`. Stage `demo`. Video gets only the time the demo needs.
- **Live visualizers** (`pipeline/visuals/live.py`): scope, spectrum (+ moving filter-cutoff marker), spectrogram, waveform,
  envelope, chain, meter; `live` beat shows two at once. Drawn from the same WAV the viewer hears. Lessons with demos render at 60 fps.
- **Music bed** (stage `music`): ACE-Step 1.5 via `pipeline/engines/acestep_bed.py` (untested; set engines.music.ace-step-1.5.root),
  falls back to the procedural pad (`pipeline/sound/pad.py`). Bed sits `audio.music_rel_db` under the voice, ducks while
  someone speaks, fades out around every demo.
- **Transition effects** (stage `sfx`): library/sfx/<kind>*.wav first, else procedural whoosh/rise/click/pop/impact.
- **QA** (stage `qa`, M7): loudness/true peak, black frames, long silences, frozen picture, A/V length, layout warnings from
  the scene, narration vs script when faster-whisper is installed. Failures flag the spot-check, never block.
- **Layout inspection** (M3): lesson_scene prints `layout` warnings (frame edge, caption band, title); horizontal 16:9 checked.
- **Fact-check is mandatory** for every topic (owner rule); confirmed numeric/date claims get an on-screen `cite` line.
- **GUI** (M6 v1): `GUI.bat` -> http://127.0.0.1:8765: new topic (length preset, platforms, languages, your angle),
  plan-with-the-assistant chat (proposals become topics), job queue with live log, previews per language with stage status,
  spot-check queue (approve / needs fix / reject -> package.json), settings.
- **Publishing: Postiz** (owner choice). `vc publish` / `PUBLISH.bat` / GUI Spot-check buttons: approved packages ->
  upload + scheduled post per account via the Postiz public API (key in env POSTIZ_API_KEY; channel ids in
  publishing.postiz.accounts; one post per slot; 28 calls/hour). ES is not posted to YouTube (multi-language audio
  track, added in Studio). TikTok posts carry the AI label. Cloud vs self-hosted: still to decide.
- **Thumbnails** (owner choice: local ComfyUI). `vc thumbs`: 3 variants per package (YouTube A/B test), model paints
  the scene, our code sets the title (exact EN/ES spelling). Engines: Ming-Image 0.2 (MIT, default) or MiniMax H3 Image
  (blocked by the licence gate until the owner accepts its licence). Workflows exported to config/comfy/ (README there);
  falls back to the cover frame when ComfyUI is off. Postiz uses thumbnails[0] for YouTube; `vc publish` makes missing ones.
- **Postiz self-hosted + Cloudflare Tunnel** (owner choice): `SETUP POSTIZ.bat`, guide plan/postiz-cloudflare-setup.md.
  Pipeline calls Postiz locally (localhost:4007); the public HTTPS address is for platform sign-ins and TikTok media.
- **ACE-Step 1.5:** `INSTALL ACE-STEP.bat` -> F:/projects/ACE-Step-1.5 (turbo DiT + 0.6B LM for 8 GB), then a 20 s test.
- **Spot-check thumbnails:** GUI shows the 3 thumbnails; click one to make it the YouTube thumbnail; Remake button.
- **Analytics research:** plan/analytics-toolkit.md (YouTube Studio Research + A/B tests, TikTok Creative Center,
  vidIQ / 1of10 / ViewStats / Metricool, Google Trends API alpha, YouTube Analytics + Reporting APIs for M9).
- Stages now: voice -> demo -> pace -> timing -> music -> sfx -> visuals -> assemble -> deliver -> qa -> licence -> package.
"""

ROADMAP = MARK + """
### Status update 2026-12-07 (overnight)
- M3: live audio visualizers, citation line, layout inspection, horizontal layout fixes.
- M4: audio demos (recipes), music bed (ACE-Step adapter + procedural fallback, ducking, demo gaps), transition effects.
- M6: GUI v1 (`GUI.bat`); publishing through Postiz (`vc publish`); thumbnails through ComfyUI (`vc thumbs`).
- M7: QA stage v1 (ASR needs `faster-whisper`).
- Next: first real ACE-Step run on the PC; GUI chat through Claude CLI on the PC; FilmCraft export (M5); analytics (M9).
"""

for rel, text in (("HANDOFF.md", HANDOFF), ("plan/roadmap.md", ROADMAP)):
    p = ROOT / rel
    if not p.exists():
        print(f"note: {rel} not found, skipped")
        continue
    s = p.read_text(encoding="utf-8")
    if MARK not in s:
        p.write_text(s.rstrip() + "\n\n" + text, encoding="utf-8")
print("docs updated")
