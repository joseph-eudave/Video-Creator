# Room acoustics 15 s test (ES): Phase 9 redo, Claude brain vs LM Studio brain

Date: 2026-12-20. Owner's request (2026-12-20): redo the 15 s room-acoustics test with the roadmap-v3 Phase 9
changes, applied by hand to this test, with fixes for the 15 s length, the small act-2 label and the mic stand.
Then make the same test with LM Studio as the brain and compare the two.

Folders:
- Baseline (left untouched): `topics/test-claude-room-acoustics-es-blender` (2026-12-19).
- Claude version: `topics/test-claude-room-acoustics-es-phase9`.
- LM Studio version: `topics/test-lmstudio-room-acoustics-es-phase9` (qwen3.5-9b, `vc --local`, LM Studio at
  127.0.0.1:1235).

Both versions use the same shot plan, the same continuity bible, the same Blender room code and the same gates.
Only the brain that writes and revises the script is different.

## What Phase 9 added here (by hand, not yet in the pipeline)

| Phase 9 item | What it is in this test |
|---|---|
| 9.1 structured shot plan + deterministic checks | `lessons/<id>/shotplan.json`: claims, segments with word caps (10 per segment, 30 total, 15.5 s voiced), `must_say` per segment, exact labels, and 6 shots (camera path, lens, move, label anchor). `phase9.py check` gates words, labels, voiced length and the pipeline's own rule checks (`brain.writer._checked`: hook length etc.). `phase9.py revise` sends failed checks plus caps to the writer. |
| 9.2 storyboard / animatic | `render_room.py --stills` renders low-sample stills per shot; `build/es/animatic-sheet*.png`. Problems were caught here before any full render. |
| 9.3 continuity bible | `continuity.json`: palette, label rules (max 2 per shot, 16 chars, min height 3.5 % of frame, safe area), camera rules (lens 18-26 mm, hard cuts, one move per shot, 1 m from props, title band clear, mic stand at most 45 % of frame height). |
| 9.4 shot-level review | `render_room.py --check-only` runs `check_shot()` in Blender for each shot: props too near, mic stand height, bright objects in the title band, label size, label in the safe area at start/middle/end, label hidden behind solid objects (5x3 grid of rays), bass wave crossing a label. Writes `build/es/room-checks/shot-checks.json`. |
| 9.5 AI inserts | not used (gated in the roadmap). |
| 9.6 cost | brain calls and time below. |

## Claude version vs the 2026-12-19 baseline

| | Baseline (2026-12-19) | Phase 9 redo (Claude) |
|---|---|---|
| Length | 18.7 s (44 words) | 15.15 s voiced (30 words), gate passes |
| Shots | 3 acts, continuous camera; act 3 one static wide shot of 7.6 s | 6 shots with hard cuts, each with one move (push in, pan, crane down, push in, truck, pull out) |
| Act-2 label | "graves irregulares en el centro del cuarto", unreadable on a phone | "onda de graves" and "esquina", each about 4.2 % of frame height, inside the safe area |
| Labels | shrank to a dot when leaving | fixed size on screen, face the camera, appear and vanish on the cut |
| Mic stand | base filled the foreground of the corner shot | cameras moved; Blender check enforces 1 m from props and the 45 % stand rule |
| Title band | ceiling lamp under the title in acts 1 and 3 | lamp moved; corner glow and standing wave lowered; check keeps bright objects out of the top 14 % |
| Script | ES reviewer flagged 11 items, 3 claims | final Claude-judge review: all claims correct; tone notes remain (see below) |

## Claude vs LM Studio

| | Claude (writer Sonnet, reviewer Opus) | LM Studio (qwen3.5-9b writer and reviewer) |
|---|---|---|
| Brain calls / brain time (write + Phase 9 rounds) | 77 calls, 1333 s | 66 calls, 1860 s |
| First write | ES 42 words (~17 s), over the plan | EN and ES both failed the hook rule (10-12 word first sentence); ES 36 words |
| Phase 9 rounds | ES loop oscillated 5 rounds on tone; finished by a director edit (below) | 5 rounds; ended with every gate passing except one label, which the gate now copies from the plan |
| Labels | brain followed the plan's labels | brain dropped the second label per segment, then renamed one ("onda larga"); fixed by taking labels from the plan |
| Final ES narration | "La pared refleja el sonido. Llega después y lo enturbia." / "Ciertos graves rebotan y crecen, sobre todo en las esquinas." / "Los paneles absorben reflexiones; los graves, trampas, no espuma fina." | "La reflexión de la pared borra el sonido directo." / "Las ondas largas se acumulan en las esquinas." / "Los paneles absorben reflejos; las trampas en esquinas sí." |
| Voiced length | 15.15 s (video 15.17 s) | 11.8 s (26 words) |
| Same judge (Claude reviewer, `judge.py`) | final run: 0 claims wrong, 3 uncertain (s01 dropped "justo" and "Llega" can read as "the wall arrives"; s02 lacks "entre paredes"; no `hooks` field); tone: "rebotan" colloquial, s03 ellipsis hard to follow by ear | 8 claims not correct: title "suena grave" means low-pitched, not boomy; "borra" overstates; s02 never says "graves"; "reflejos" is a calque; s03 "...sí" is broken and implies panels do nothing; sources not URLs |
| Missing content | none | the "some bass notes get louder" point (room modes) is gone; "thin foam does little for bass" is gone |
| Pictures | identical room, shots and label styling (same code); the shots are shorter because the video is shorter | same |

Verdict: with the same shot plan, bible, examples and gates, the LM Studio version passes the mechanical gates
(length, words, labels, hook) and the picture is as good, because the picture comes from the plan, not from the
brain. The words are not as good: the Claude judge finds 8 problems, including a wrong title and two lost
claims, against 0 wrong claims (3 uncertain) for Claude. A Spanish speaker would notice "suena grave" and the broken last
sentence. The LM Studio script is not publishable without a human or Claude pass on the words.

## Honest notes

- Director edit (Claude version): the Sonnet/Opus loop kept trading one tone note for another under the 10-word
  caps. The final Spanish lines were set by hand from the reviewer's own suggested wording, and the hook was
  edited three times (hook rule, the judge's "you hear the reflection, not the wall", then a colon pause that
  pushed the voiced length to 15.65 s). Each edit is recorded in `script.es.json` under `phase9.director_edit`;
  the brain's own last versions are in `lessons/<id>/phase9-history/`. The LM Studio version had no director edit
  except the labels, which the gate now takes from the plan for both versions.
- The 10-word cap per segment is what makes 15 s possible in Spanish at this voice's rate (2.26 words/s plus
  about 2.1 s of gaps), and it is also why both scripts are terse.
- The Claude judge was the same model family as the Claude writer, so it may favour Claude's wording. The LM
  Studio problems it found are concrete (wrong word for "boomy", missing claims), not matters of taste.
