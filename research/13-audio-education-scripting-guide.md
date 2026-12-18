# 13 — Audio-education scripting guide (patterns from 150 YouTube lessons)

**Run date:** 2026-12-14 · **Status:** research only, nothing in the pipeline changed · **Source:** the owner's
playlist `PLbYxLyWQQ7wDiO53P_vBoepmO24yVI2gr` (168 entries).
Downloaded media was used only for local analysis in `D:\projects\video-watch\` and has been deleted after each
video. This guide quotes creators only in short phrases, with timestamps, so you can check the moment yourself.
Timestamps are `m:ss` into the video; `#NNN` is the playlist position (Appendix A lists them all).

How to read it: §1 is the short version. §2–§9 are the rules with examples. §10 is what to avoid. §11 lists
topics and gaps. §12 maps the rules to Video-Creator's beats. The appendices hold the per-video evidence.

---

## 1. The short version: 15 rules

1. **Make them hear the point in the first 15 seconds.** Play the problem, the result or the illusion before you
   explain anything. The biggest concept videos all open on sound: #019 (0:00 "appears to violate the laws of
   acoustics" + demo), #052 (illusion menu + headphone warning by 0:17), #096 (square-wave music that "wasn't
   actually square waves", 0:40), #163 (0:00 "it speeds up forever").
2. **One idea per video, said in one sentence, early.** #096 "your ear hears frequencies and their loudness... the
   only thing that's different is the phase" (1:21). #123 the equal-loudness graph on screen, read in one line: "the further
   down, the more sensitive" (0:20). #049's "golden rule" (3:58).
3. **Every claim gets a sound.** The best explainers alternate *say → play → say what you just heard*. #044 never
   makes a claim about harmonics without playing it; #159 plays every one of 10 tips on violin right after it is stated.
4. **Change one thing at a time over a constant example.** One melody re-harmonised step by step (#026), one
   chord progression through ten melody tips (#159), one beat with low vs high sounds (#093 9:02).
5. **Start from the smallest example that shows it.** A sine, two chords, one bar: #042 starts with "A to B, two
   chords" (1:00), #155 starts with air pressure, #163 builds a three-layer Risset rhythm (0:40) before the film score.
6. **Give the listener a job.** Predict, guess, compare: "your job is to tell me whether the second note is higher
   or lower" (#119 1:20), "tell me what instruments are playing this melody" (#156 0:00), "how much delay do you
   think I should try?" (#103 8:09).
7. **Name the wrong belief, then break it with a test.** Dan Worrall's pattern (#049, #050, #065): state the
   intuitive conclusion ("it seems logical to conclude", #049 2:10), show why it fails, give the rule, rewrite the
   title as the answer.
8. **One mental model, used all the way through.** Gibson's coloured spheres between the speakers (#035) carry a
   2.5-hour course; Keithson's "key centre with strands" (#160 1:41); Mattie's "a compressor is an envelope" (#136 1:20).
9. **Analogy first, then say where it breaks.** #049: sample rate is like SD vs HD video (0:22), "but it's not
   quite as simple" (1:04). #019 flags its own analogy: "might not be the best analogy" (7:12).
10. **Collapse jargon into plain words.** "Karplus-Strong is just a fancy name for a comb filter, which is another
    fancy name for a delay with feedback" (#126 0:21). "A comb filter is just a really short delay in parallel with
    the dry signal" (#121 30:09).
11. **Map every knob to what the ear hears.** Feedback = how long it rings, delay length = pitch, exciter = timbre
    (#126 0:42). Formant down = "a much larger person... a giant" (#134 29:33).
12. **Tell people how to listen.** Headphones or not, volume warnings, what to listen for, which ear: #052 (0:28),
    #103 ("this is the point where I should tell you to plug in headphones", 4:06), #008 ("on your right ear you're
    gonna hear the shaker", 7:17).
13. **Compare fairly: same level, same phrase.** Loudness-matched A/B is what separates real demos from tricks
    (#025 1:41, #074 1:35, #107 0:40, #136 4:23).
14. **Admit the limits.** "Nobody truly understands why it happens" (#019 5:31); "there are other things going on I
    just can't pick up on" (#163 7:17); "this model is not perfect" (#121 17:00). It costs nothing and builds trust.
15. **Pay off what you promised, then stop.** Close the loop to the hook (#156 returns to Ravel, #021 reveals the
    background music was in 11/4 all along, 10:28). Don't put plugs, sponsors or announcements before the value.

---

## 2. Scope and method

**What was analysed.** The playlist has 168 entries (52.9 h). Four were unavailable (#006, #010, #029, #033). Eleven
were off-topic and skipped (#031 music video, #034 leatherwork, #036 rap video, #054 3D modelling, #055 prank,
#056 investing, #061 DJ compilation, #063/#064 Unreal Engine, #120 voice-acting, #149 one-hour DJ practice). #105
(a 6¾-hour plugin ranking) was read from metadata and the opening only. That leaves **150 analysed videos from 119
channels, 49 hours**, in English plus one in Spanish (#090) and one in Portuguese with burned-in English subtitles (#053).

**Tools** (all installed in `D:\projects\video-watch\.venv`, outside Video-Creator; CPU only, so the running build
kept the GPU):
- `yt-dlp` for metadata, chapters and subtitles (json3; English first, then the original language).
- `claude-real-video` 2.1.0 (github.com, open source) for frame extraction at 360p, up to 300 frames a video.
- PySceneDetect (content detector, threshold 27) for cuts per minute and shot length.
- RapidOCR for on-screen text (share of frames with text, and what it says).
- `faster-whisper` (small, int8, CPU) for the few videos with no subtitles.
- Own scripts in `D:\projects\video-watch\scripts\`: `vis.py` (visual pass), `tx.py` (subtitles → timed text and
  words per minute), `digest.py` (per-video reading digest), `agg.py` (numbers below).

**How each video was read.** For each video I read its metadata and chapters, the full first two minutes, the first
words of every later minute, cue lines (analogies, "listen", "imagine", myth words), the OCR text, and a contact
sheet of 12 frames. Per-video notes (topic, teaching, hook, pacing, visuals, length) are in Appendix B.

**Limits.**
- 26 videos hit YouTube's "confirm you're not a bot" check during the visual pass. A slow one-at-a-time retry
  recovered 24; two (#092, #142) stay blocked and have transcript-based notes only ("–" in Appendix A). No browser
  cookies were used.
- Nine videos have no transcript at all. Five are silent caption-only videos (#099, #116, #147, #158, #161), so they
  were read from on-screen text. For the four with speech (#013, #027, #051, #075) a Whisper pass was attempted;
  see "Pending" at the end.
- Words per minute come from auto-captions. They count all words over the whole video, so music-heavy videos read
  slow. Use them as a rough guide.
- View counts depend on channel size, age and topic as much as on scripting. Numbers in §3 are patterns, not causes.
- This is the owner's playlist, not a random sample. It leans towards electronic music production (FL Studio,
  Serum, bass music) and towards popular videos.

---

## 3. What the numbers say

| Measure (150 videos) | Lowest | 25% | Median | 75% | Highest |
|---|---|---|---|---|---|
| Length (min) | 0.8 | 7.6 | 12.3 | 17.8 | 405 |
| Speaking rate (wpm, 137 with speech) | 70 | 133 | 159 | 178 | 246 |
| Cuts per minute (148 with frames) | 0 | 0.9 | 2.8 | 7.2 | 25.6 |
| Frames with on-screen text (%) | 0 | 26 | 49 | 71 | 100 |
| Views (thousands) | 0.3 | 20 | 102 | 290 | 4,244 |

| Length | Videos | Median views |
|---|---|---|
| under 3 min | 12 | 17k |
| 3–8 min | 31 | 54k |
| 8–15 min | 55 | 160k |
| 15–30 min | 38 | 158k |
| over 30 min | 14 | 41k |

What I take from it:
- **Length.** The sweet spot in this set is **8–30 minutes** for a full lesson. Very short videos only did well
  when the whole video *is* one testable sound (#128, 2 min, 156k views on a 319-subscriber channel; #097, a 56 s
  Short). Live streams and long sessions (#020, #053, #002) teach slowly and reach fewer people.
- **Speaking rate does not decide success.** The slow third (70–142 wpm), the middle and the fast third all have
  median views around 100–130k. Concept explainers sit at 130–160 wpm (#155 131, #049 137, #021 142, #052 152).
  Lists and tip videos run at 190–246 (#017 246, #154 242, #132 222).
- **Cuts go with format, not quality.** More cuts correlate with more views (median 42k → 126k → 169k by tercile),
  but the fast-cut videos are mostly listicles and personality channels (#077 25.6, #132 19.8, #073 13.5, #084 13.5). Some
  of the most watched concept videos have almost no cuts: #052 (0.1 cuts/min, 2.1M), #155 (0.1, 693k), #049 (scripted
  screen recording, 573k). **A clear model plus sound beats editing speed.**
- **Text on screen is normal.** Half of all frames carry text. The best use it for structure (numbered cards,
  definitions, formulas), not as a transcript.
- **Reach outliers** (views ÷ subscribers) are almost all *one sharp, specific thing*: an exact search problem
  (#009 "loop a sample like an infinite note", 488×), a correct illusion (#128, 488×), one coherent course (#035),
  one simple recipe (#012 film-music formulas), one concept twist (#096 "The Other Square Wave", 68×).

---

## 4. Formats seen, and which ones teach

Format tags in Appendix A. Count and median views in brackets. Of the 11 videos over a million views, 5 are
concept explainers, 3 tips lists, 2 mystery/illusion videos and 1 a course.

| Tag | Format | Examples | Verdict for teaching |
|---|---|---|---|
| C | Concept explainer: one idea, built up with sound (35, 107k) | #044 harmonic series, #155 maths of sound, #096 phase, #021 polyrhythms, #123 equal-loudness | **Best model for Sinwave.** Highest share of million-view videos. |
| M | Myth-buster / argument: wrong belief → test → rule (12, 101k) | #049 sample rates, #050 mono, #065 bass, #025 recording gain, #151 10 backwards things | Excellent when there is a real test. Weak when it is only a hot take (#076, #102). |
| Q | Mystery or illusion: "have you noticed…?" → clues → reveal (10, 228k) | #057 FL pan law, #078 multiband phase, #052 illusions, #119 tritone paradox, #163 Risset rhythm | Strongest hooks in the set; great for short videos. |
| T | Tips list / countdown (26, 180k) | #047 21 mixing tips, #159 10 melody tips, #024 supersaws | Good reach. Teaches when each tip has a why and a sound (#159); shallow otherwise (#045). |
| R | Recipe / walkthrough: build one sound or chain (32, 18k) | #014 HyperGrowl, #086 snares, #143 Doom bass | Teaches when it explains *why* each step; settings dictation otherwise (#004, #060, #109). The lowest-reach format in the set. |
| P | Product tour / review (12, 55k) | #066, #090, #145 | Little transferable teaching. |
| J | Journey / challenge / devlog (5, 290k) | #082 extratone, #100 making a plugin, #080 AI instrument | Good story engine; teaching is a side dish. |
| F | Framework / mindset (4, 320k) | #084 EQ decision framework, #079 CTZ, #043 sound-design sessions | Strong when the framework is a named decision tree (#084). |
| K | Course / lecture (3, 997k) | #035 Gibson, #030 orchestral day one, #139 | Works with one mental model; long. |
| L | Live stream / long session (3, 125k) | #020, #053, #002 | Reference only; poor density. |
| S | Silent, captions only (7, 13k) | #015 (629k), #022, #147 | Works for one quick procedure; can't explain why. |
| D | Documentary / studio visit (1, 198k) | #013 | — |

---

## 5. Hook types (with the best examples)

The hook is everything before the first teaching sentence. In the best videos it lasts **10–40 seconds**
and the first teaching sentence comes by **0:30–1:20**. Ten types appear again and again:

| # | Hook type | What it does | Examples |
|---|---|---|---|
| H1 | **Play the problem** | The viewer hears what's wrong before any words | #009 "are you sick and tired of your samples... sounding like this?" (0:00); #078 "I've done everything right" then numbers go wrong (0:00–1:21); #111 ">5 dB of overs" (1:01) |
| H2 | **Play the result first** | A finished sound, then "here's how" | #106 (0:00 "it really is that simple"), #115 frogs "synthesized entirely from scratch" (0:00), #089, #138 (the whole trick in 25 s), #080 |
| H3 | **Impossible claim** | Something that seems to break physics or logic | #019 "appears to violate the laws of acoustics"; #163 "speeds up forever, yet never too fast" (0:00); #125 "I invented an audio filter" |
| H4 | **Challenge the listener** | A test the viewer takes | #156 guess the instruments (0:00); #119 higher or lower (1:20); #128 "which one do you think is higher?" (0:40); #021 "how would I snap seven evenly spaced beats?" (0:00) |
| H5 | **Relatable observation / mystery** | "Have you ever noticed…?" | #057 sample quieter in the sampler (0:00); #039 exports quieter; #140 builds an engine sound from sawtooth waves to explain it (0:00–0:42) |
| H6 | **Wrong belief stated** | Names the myth the viewer holds | #049 title "The Higher the Better, Right?"; #050 "who listens in mono in 2019?" (0:00); #164 "I don't agree it's unpredictable" (0:00–0:40); #152 "using variation the wrong way" (0:00) |
| H7 | **Paradox / counter-intuitive** | "Do the opposite" | #151 "more light to film dark" (1:04); #074 lower ceiling sounds louder; #096 "Square waves are a lie" |
| H8 | **Famous song or film** | Borrow attention from culture | #119 Limp Bizkit; #163 The Odyssey; #156 Boléro; #122 Skrillex/Bieber; #153 Doom |
| H9 | **Viewer's words / comments** | Answer a real question | #065 the viewer's problem in their own words (0:00–0:44); #090 comment screenshots; #103 comment objections (0:22) |
| H10 | **Confession / reversal** | "I used to think X" | #043 "I completely 180'd" (0:00); #017 "I'm running out of stuff to teach you" (0:00); #121 "I didn't even know if it was possible" (0:51) |

Hook rules that held across the set:
- **Sound before speech, or within the first sentence.** H1–H4 all put audio in the first 20 seconds.
- **State the payoff and the scope.** "By the end you won't have any confusion" (#046 0:00); "I'll show when this
  works and when it's more trouble than it's worth" (#107 0:20).
- **Say who it's for.** "Aimed at beginners and intermediates" (#093 1:00); "if you're familiar, skip to the second
  part" (#133 0:00).
- **Open a loop you close at the end.** "At the end I show you how to make it 304% easier" (#058 0:00);
  "one trick for the most difficult instrument" paid off at the end (#077).
- **No plugs, sponsors, giveaways or channel news before the first teaching sentence.** See §10.

---

## 6. Structures that work (templates)

Each template below is a sequence of beats. Section §12 maps them to Video-Creator's beats.

**S1 — Problem → mechanism → fix → why it works** (#078, #057, #110, #138)
1. Play the problem. 2. Rule out the obvious suspects. 3. Show the evidence (scope, meter, analyser).
4. One-click fix: "Boom, fixed. I could end the video" (#078 2:42). 5. *Then* the why, with a simple signal (square
wave, sine). 6. Where else this applies.

**S2 — Myth-buster** (#049, #050, #065, #025)
1. The belief, in the viewer's words. 2. Why it seems right, shown ("it seems logical to conclude", #049 2:10).
3. The test, with fair conditions (same level, same source). 4. The result, including what you can't hear.
5. The rule in one line. 6. The title, rewritten as the answer (#049 28:04).

**S3 — Mystery / illusion** (#163, #119, #052, #096)
1. The effect, heard. 2. "I had to figure it out" (#163 0:20). 3. A minimal model you can hear (three layers,
two tones). 4. The known cousin (Shepard tone ↔ Risset rhythm; Penrose stairs as a picture). 5. The shared principle
in one sentence ("fade something out so your ear loses track of it", #163 1:41). 6. Back to the real music.

**S4 — Constant-variable ladder** (#026, #159, #042, #093)
1. One fixed example (a melody, a progression, a beat). 2. Change one thing; play it. 3. Name what changed.
4. Repeat, from the most obvious change to the most subtle (#159 counts down from 10, 1:02). 5. Final version
that combines them (#159 17:12).

**S5 — Decompose the real thing → model → build** (#086, #106, #121, #115, #140)
1. The real sound and what produces it physically (stick, head, wires, room: #086 2:45). 2. What existing methods
miss (#106 0:20–1:42). 3. One model per part. 4. Build each part, hear each part. 5. Combine, compare with the real thing.

**S6 — First principles chain** (#155, #044, #108)
Air pressure → frequency → ratio → octave → semitone → consonance → harmonics → timbre → waveforms (#155). Each step
needs only the one before it. #044's description says it out loud: "everything builds on what came before".

**S7 — Default + exceptions** (#148, #101, #046)
"Make the baseline assumption that linear phase isn't necessary" (#148 0:00), then exactly three cases where it
matters, each with a test. Good for anything where beginners over-apply a tool.

**S8 — Framework, not settings** (#084, #160, #136)
"I'm not here to show you my EQ settings, that won't help you; I want to give you the framework" (#084 0:20).
A decision tree (what competes? static or dynamic? mono or stereo?) that transfers to any track.

**S9 — Result-first rebuild** (#089, #106, #153)
Play the finished thing → strip it to the beginner version → add one layer at a time, each heard (#089 1:00–3:22).
#153 adds an analysis step first: "three elements make this sound unique" (0:43).

**S10 — Paradox list** (#151, #081)
"N things everyone gets backward": belief → why it fails → demo. Works if every item has a demo.

---

## 7. Explaining hard ideas: 14 techniques

1. **Minimal example first.** One sine, two notes, two chords, one loop. #042 starts with two chords (1:00); #021
   does polyrhythm in *seconds* (3 every 3 s vs 4 every 4 s, LCM 12 s, 1:08) before beats.
2. **Pick numbers that are easy.** #136 picks 100 BPM "so the numbers don't get crazy" (2:41); #156 uses 55 Hz × 2,
   × 3, × 4 (1:51); #127 "multiply 400 by 1.2 and you get its minor third".
3. **Analogy, then its limit.** Clock hours for the Camelot wheel (#040 2:41); a school bus for an audio bus (#047
   2:02); a sports team for arrangement roles (#152 5:55); SD/HD video for sample rates, then "not quite as simple"
   (#049 1:04).
4. **Definition chains that end in something familiar.** "Fancy name for a comb filter… fancy name for a delay with
   feedback" (#126 0:21). "A reverb is basically a complex matrix of delays" (#121 14:56). "An oscillator and an LFO
   are basically the same thing, only the LFO oscillates way slower" (#129 7:51).
5. **Parameter → percept tables.** Each control described by what it *sounds like*: low-pass in a string loop =
   palm-muted vs bright guitar (#165 2:28); FM ratio 2:1 = square-like, high ratios = metallic (#164, rules of thumb at 6:52);
   front head tight = tone, loose = punch (#117 1:01).
6. **Isolate one variable.** Same mic and performance at two gains (#025 0:40); a 1:1 multiband split with no
   compression to show phase alone (#133 1:40); one sine vs four sines for "density" (#142 0:20).
7. **Make the invisible visible.** Oscilloscope for phase (#078 1:41, #096), goniometer for stereo (#050 10:01),
   spectrum for comb notches with pink noise (#125 1:01), equal-loudness graph (#123 0:00), rotating circles for
   Fourier series (#096, #155).
8. **Use test signals when music hides the effect.** "A sine test is the clearest and easiest to hear" (#148 6:27);
   impulse "same volume at every frequency" (#048 3:01); pink noise (#050, #125).
9. **Hear the difference itself.** Delta / null signals: invert the dry and hear only what the process removes
   (#095 7:30).
10. **Socratic elimination.** "A reverb plugin isn't going to create new frequencies… can you think of an effect
    that gets brighter as it gets louder? That's right, distortion" (#121 9:10).
11. **Physical story.** Wave travels down the string, reflects inverted at the nut (#126 1:04); highs die first in a
    room so tails get duller (#005 7:54); "the only reason kicks sound thumpy is that we shove a microphone inside"
    (#106 4:24).
12. **Coin a name.** HyperGrowl (#014), body bass vs brain bass (#065 8:38), wormhole method (#118), CTZ (#079),
    color slop (#146). A name gives the viewer a handle to remember and search.
13. **Reframe the category.** "The 808 is not a drum, it is a melodic instrument" (#016 1:21); "compression isn't
    just volume, it's about timing" (#136 1:20); "ears are complicated, microphones are simple" (#101 1:41).
14. **Layer depth instead of cutting it.** Optional pop-ups "not necessary to follow along" (#108 0:20); "you don't
    need to go that deep to use them" (#126 4:07); Woochia's caption footnotes (#129). The main line stays simple.

---

## 8. Listening moments

This is what audio teaching has and other teaching doesn't. The rules:

- **Say what to listen for before you play it.** "Look out for that click" (#008 2:01); "listen to how much worse the mix sounds, specifically the drums" (#074 1:35).
- **Before/after with the same phrase, at the same loudness.** Level-matched A/B is the rule in the trusted videos
  (#025 1:41, #107 0:40 at -8 LUFS, #136 4:23, #088 0:00 "so you can decide if they're worth
  trying"). Louder always sounds better, so unmatched A/B misleads.
- **Exaggerate first, then dial back.** Threshold low and ratio high to *find* the attack click, then back off
  (#008); "I really want to hear results" (#138 3:48).
- **Play it again.** "Let's hear it again" (#118 4:53, #168 7:41). One listen is rarely enough for a subtle change.
- **Prediction before listening.** Describe it before they hear it: "more fun if I described it before you listen"
  (#082 0:20); "your job is to tell me…" (#119 1:20).
- **Listening UX.** Headphones or speakers, volume warnings, phone speakers: #052 (0:28 on-screen warnings), #103
  (4:06–4:27), #113 "watch your ears" (1:06), #072 "be very careful with the volumes" (1:41), #088 laptop caveat (6:04).
- **Tell the truth about subtle differences.** "I truly cannot hear a difference" (#025 4:25); "sometimes you might not hear any difference at all" (#103 11:55).
- **Leave space.** The top concept videos give music a big share of the runtime: #012 (about half is listening
  examples, 93 wpm), #030 (31 music tags), #160 (102). For a narrated animated lesson, plan **listening beats of 2–6 s
  with no narration**.

---

## 9. Pacing, length, on-screen text and visuals

**Script pacing**
- Concept narration: **130–160 wpm**. That is about **140 words per minute of narration**, before listening gaps.
  A 60 s Short with 15 s of listening is about 100–110 words; a 10-minute lesson is about 1,200–1,400 words.
- First teaching sentence by 0:30 in a long video, by 0:05 in a Short.
- One idea per 20–40 s: the strong explainers change the visual or the example at that rhythm even with no camera cuts
  (#155: one continuous animation, 13.6 visual changes per minute).
- Put a **recap or "why it matters" every 3–5 minutes** in long videos (#003 recap 15:11; #117 THE RESULT chapter;
  #152 numbered takeaways).
- End on the payoff and one next step. Short outros beat long community speeches (#002 spends 5 min on forum advice).

**On-screen text**
- Section cards in caps: numbered tips (#024 "TIP#1", #047 "TIP #5", #081 "Bad Habit #N"), questions as hinges
  (#156 "WHAT DOES THIS HAVE TO DO WITH ORCHESTRATION?" 4:28).
- **Definition cards:** "A bus is when you change the output of all the tracks…" (#047 2:05); "Gain is how loud a
  track is before any processing" (#046 2:40); BEATS / MEASURES / DOWNBEAT (#093 4:58).
- **Formula cards with a plain rule next to them:** "10 dB for 10× power, 20 dB for 10× voltage" (#108 6:03);
  one ratio or equation per step (#155, octave = 2×, semitone = 2^(1/12)); 60,000 / BPM (#136, #005).
- **Rule cards:** "ONE UP/DOWN & SAME LETTER" (#040 3:03); "more resonance = more feedback" (#143 4:13).
- **Honesty cards:** "SPECULATION / THIS IS NOT MEDICAL ADVICE" (#123 4:41); "just for demo purposes, don't do this
  to a master" (#098 6:58).
- Kinetic word-by-word captions are common in fast tips channels (#076 87%, #097 97%, #082 77%). Useful for
  silent viewing on phones. For concepts, short labels on the diagram work better than a running transcript.

**Visuals that carried the teaching** (from the contact sheets)
- Clean diagram on a plain background, one object at a time, labels next to the thing: #155 (dark slate, speaker →
  pressure lines → ear; fundamental ×2 ×3 ×4 stacked waves; spectra), #052 (black slides, one illusion title and one
  simple animation each).
- A single recurring object: #035's 3D box between two speakers; #096's rotating circles next to the waveform;
  #159 keeps the score of the Andalusian cadence on screen while tips change.
- Instruments and scopes in shot when the point is physical (#044 guitar and strings; #117 the drum).
- Talking head + screen works for personalities (#163, #159, #123), but the concept images (scores, wave
  stacks, spectra) are what the viewer has to see.

---

## 10. What to avoid (with examples)

| Anti-pattern | Why it fails | Examples |
|---|---|---|
| **Settings dictation** | Values with no reason teach nothing transferable; the viewer copies and fails at another tempo or source (#136 0:20 explains why) | #109 "the pre-delay to 22 ms… the decay to 7" (0:20–2:00); #060 "drop the cutoff to 0.284… sorry, 0.170" (1:09); #004; #130 |
| **Plugs and news before value** | Delays the payoff when attention is highest | #011 sales plug before content (0:40); #068 giveaway winners for 1:23; #102 plugin announcement at 0:47; #151 side-channel teaser (0:20–0:40); #104 like/subscribe at 0:00 |
| **Install steps before the idea** | Seven minutes of setup before you know why | #062 |
| **Demos with no sound or no comparison** | Audio teaching without audio | #048 ("screencasting software isn't set up", 19:16); #071 amp-sim ranking with little audio |
| **Unfair A/B** | Louder wins; different phrases can't be compared | Contrast with #025, #107 and #136, which match levels |
| **Confident errors** | One wrong fact costs the whole video's trust | #098 says 6 dB doubles perceived loudness and the number of ones and zeros (1:20–1:40); 6 dB doubles *amplitude*, and a perceived doubling is nearer 10 dB. #070 ties Nyquist to "Drake's underwater sounds" (3:03); #076 "every 3 dB is double the volume" (1:21), true only for power |
| **Overclaiming titles** | "Mathematically perfect", "scam", "revolutionized" invite distrust if the content hedges | #136, #102, #133 |
| **Jargon left undefined** | Loses beginners | #104 ("999", "pogo"); #004 |
| **Rambling live delivery** | Low density; long silent tweaking | #020 (2 h stream), #053 (7-minute thank-you intro), #001 silent stretches |
| **List with no why** | High reach, little learning | #045 "let's take a listen" ×8 with read-out features |
| **Too many promos** | Five self-promo cards in a 10-minute video | #133 |
| **Ending far from the topic** | Long community/career speeches | #002 (5 min), #139 client-finding section |
| **Hot take without a test** | Contrarian claims need the same test as myth-busting | #076 (partly tested), #102 |

---

## 11. Topics covered, and the gaps

**Well covered** (several good videos each):
- Compression: attack/release by ear (#008), timing/tempo sync (#136), look-ahead (#138), science (#098), serial (#047).
- Loudness, clipping, limiting, maximising (#003, #074, #078, #107, #102, #081, #076).
- Gain staging (#046 vs #076, two opposite takes).
- Sidechain variants: ring-mod sidechain (#091, #094, #111), Patcher (#087), low end (#142).
- Kick and bass: hardcore/hardstyle (#001, #020, #104), psytrance (#004, #133), 808s (#016), physical kicks (#106, #117).
- Synthesis types: overview (#129), FM (#162, #164), physical modelling and waveguides (#126, #165, #166, #114),
  additive/sine (#124), wavetable resampling (#014), cymbals and snares from physics (#121, #086, #167).
- Harmonic series, timbre and tuning maths (#044, #155, #156, #157).
- Psychoacoustics and illusions (#052, #019, #119, #128, #163, #096, #123).
- Stereo, mono and phase (#050, #103, #148, #057, #078).
- Sample rates and aliasing (#049, #102).
- Harmony, melody and rhythm for producers (#012, #026, #042, #041, #159, #160, #118/#168, #093, #021, #112).
- Arrangement and loops (#152), orchestration (#030, #089, #139, #156).

**Gaps nobody covers well in this set** (chances for Sinwave):
1. **Correct loudness perception.** dB vs perceived loudness (phon, sone, the ~10 dB "twice as loud" rule) is
   either missing or wrong (#098, #076). A clear, correct version is badly needed.
2. **Filters from scratch.** What a filter does, slope, resonance and the phase shift it brings are only touched in
   passing (#148, #133, #125). No clean beginner explainer.
3. **Envelopes, LFOs and modulation basics.** Everyone uses them; nobody explains them from zero.
4. **Reverb and delay physics.** Early reflections, RT60, absorption, why tails get darker: only #005 (2011) does it
   properly.
5. **Microphones and recording.** Polar patterns, proximity effect, placement: absent beyond #025 (gain) and #101
   (head movement).
6. **Room acoustics and monitoring.** Only a DIY sine-sweep room test (#142 0:40) and the equal-loudness curve (#123).
7. **Bit depth and dither.** Covered as numbers (#108) but never heard (dither, noise floor, truncation).
8. **Saturation theory.** Even vs odd harmonics and transfer curves: only "think of this like a graph" (#113 4:19).
9. **Gates, expanders and transient shapers** as dynamics tools in their own right.
10. **Ear training.** Recognising frequency bands or compression by ear: mentioned (#016, #136) but never taught.
11. **Hearing health.** One segment (#101, from 9:26, with a high-frequency test tone).
12. **Spanish-language audio education.** One Spanish video in 150 (#090, a feature tour). A gap that matches
    Sinwave's ES channel.
13. **Spatial audio** (binaural, HRTF, Atmos): only touched by #103.

---

## 12. Using this in Video-Creator

The beat types in `pipeline/visuals/beats.py` (`statement`, `equation`, `plot`, `sum_of`, `bars`, `compare`,
`steps`, `number`, `timeline`, `keep`, `keyboard`, `diagram`, `manim`, `icon`, `image`, `object`, `title`,
`illustration`, Blender scenes) already cover what the best explainers show. Suggested mapping:

| Guide element | Beat | Note |
|---|---|---|
| Hook: play the problem/result (H1–H2) | `plot` of the waveform or spectrum + the sound on the music/sfx track | Sound first; text after |
| Hook: challenge (H4) | `compare` (A vs B) + a silent listening gap + `statement` reveal | "Which one is higher?" |
| One-sentence idea (rule 2) | `statement` | Reuse it at the end |
| Formula + plain rule | `equation` then `statement` | e.g. f × 2 = octave, "same ratio = same step" |
| Fourier / harmonics | `sum_of`, `plot`, `bars` (harmonic amplitudes) | #155 and #096 style |
| Constant-variable ladder (S4) | `keep` the fixed object (`keyboard`, score, waveform) + `compare` for each change | Fixes the "nothing stays on screen" issue noted in research 10 |
| Steps of a build (S5, S9) | `steps` with one item highlighted per segment | |
| Mental model (rule 8) | `diagram` or `manim`, reused across segments with `keep` | |
| Numbers that matter | `number` (e.g. "-8 LUFS", "60,000 ÷ BPM") | |
| History / context | `timeline` | #162 FM history, #050 Blumlein |
| Myth-buster (S2) | `statement` (belief) → `compare` (test) → `statement` (rule) | |

**Script template for a 60–90 s Short (about 110–180 words)**
1. 0–3 s: the sound (problem, result or illusion) + a 3–5 word `title`.
2. 3–10 s: the question or challenge, one sentence. Optional silent listening gap.
3. 10–40 s: the one idea, built from the minimal example; each claim followed by sound.
4. 40–55 s: the reveal or rule in one sentence (`statement`).
5. 55–60 s: where you'll hear it in real music, or one thing to try. No plug.

**Script template for a 6–12 min lesson (about 800–1,500 words)**
1. Hook (≤30 s): H1–H4, the payoff and who it's for.
2. Minimal model (1–2 min): smallest example + one mental model you will reuse.
3. Ladder (3–6 min): 3–6 steps on a constant example; each = say → play → name what changed; a recap card halfway.
4. Real music (1–2 min): apply it to a real-sounding example; level-matched A/B.
5. Limits (15–30 s): where it doesn't apply, what we simplified.
6. Payoff (≤30 s): back to the hook; the one-line rule.

**Checks a reviewer (human or the fact-check gate) can apply to a script**
- Is there sound within the first 15 s? Is every claim followed by a sound or a picture?
- Is the main idea one sentence, and does it appear at least twice?
- Is every A/B the same phrase at the same loudness, and does the script say what to listen for?
- Are all jargon words defined in one clause the first time?
- Does every analogy come with its limit?
- Are numbers easy (round tempos, 100 Hz, 55 Hz × n)?
- Any claim about dB, loudness, phase or sample rate checked against a standard source? (The common errors are listed in §10.)
- Does the ending return to the hook? Is there anything promotional before the payoff?

---

## Follow-up jobs

Nothing is pending. Follow-up jobs that ran after the first draft, with results in `D:\projects\video-watch\work\`:
- The retry of the 26 bot-check-blocked visual passes recovered 24 (`vis_retry.log`); §3 and Appendix A include them.
  #092 and #142 stay without visual numbers.
- Whisper transcripts of the openings of #013, #027, #051 and #075: done and folded into Appendix B (#051 and #075
  were served as German auto-dubs, so their quotes are translated).

---

## Appendix A — per-video numbers

Format tags: C concept · M myth/argument · Q mystery/illusion · T tips list · R recipe/walkthrough · P product
tour/review · J journey/devlog · F framework/mindset · K course · L live/long session · S silent captions ·
D documentary. "–" means no data (download blocked, or silent video). wpm is over the whole video.

| # | Channel | Title | Length | Views | Year | Format | wpm | cuts/min | text % |
|---|---|---|---|---|---|---|---|---|---|
| 001 | christopherjbrown | Hardcore Kick Theory: 001 Punch, Tail, Sidechaining and Mixer Routing | 14:30 | 38k | 2014 | R | 100 | 0.7 | 49 |
| 002 | ARTFX | The most complete mixdown tutorial ever! - Ableton Tutorial Tuesday Se | 58:59 | 125k | 2014 | L | 96 | 0.8 | 36 |
| 003 | ADSR Music Production Tutorials | 3 tips for a louder mix | 20:49 | 138k | 2016 | T | 174 | 0.8 | 79 |
| 004 | Harmonic Rush | NVU | Harmonic Rush - How to Make Psy-Trance "Kick & Bass" | 25:25 | 92k | 2015 | R | 113 | 0.0 | 97 |
| 005 | pointblank music school | Logic Mixing Tutorial - Reverb Parameters - PlatinumVerb | 13:36 | 25k | 2011 | C | 149 | 0.9 | 29 |
| 007 | Asher Postman Music | 7 Producer HACKS in 5 MINUTES (FL Studio 12) | 5:19 | 759k | 2018 | T | 125 | 3.0 | 59 |
| 008 | Zen World - EvoSounds | This Tip Helped me Understand Compression | 13:24 | 105k | 2018 | C | 170 | 2.2 | 100 |
| 009 | Yajo | HOW TO LOOP SAMPLE like an INFINITE CONTINUOUS NOTE (works in FL Studi | 4:17 | 84k | 2016 | R | 147 | 0.9 | 11 |
| 011 | Zen World - EvoSounds | The Sound Of Loopers | 14:16 | 30k | 2018 | R | 181 | 2.1 | 89 |
| 012 | Scott Murphy | How to Imitate a Whole Lot of Hollywood Film Music In Four Easy Steps | 10:12 | 3.0M | 2015 | C | 93 | 2.2 | 69 |
| 013 | Sound On Sound magazine | Infected Mushroom: Making Psytrance | 19:01 | 198k | 2017 | D | – | 6.3 | 4 |
| 014 | Au5 | Au5 / The "HyperGrowl" / Serum Tutorial | 13:34 | 660k | 2018 | R | 103 | 0.2 | 17 |
| 015 | Vories | 6 TIPS AND TRICKS YOU NEED TO KNOW - FL Studio | 7:01 | 629k | 2018 | S | – | 10.2 | 61 |
| 016 | Servida Music | Tricks To Make Your 808s More Interesting! | 8:18 | 1.9M | 2018 | T | 161 | 1.9 | 87 |
| 017 | Servida Music | I Read The Fl Studio Manual And Learned This... | 1:49 | 126k | 2018 | T | 246 | 11.6 | 43 |
| 018 | Sonic Academy | How To Use Sample Magic Boost  - Introduction | 5:49 | 4k | 2017 | P | 170 | 0.7 | 35 |
| 019 | Adam Neely | SUBHARMONIC Music (Anomalous Low Frequency Vibration) | 8:40 | 364k | 2016 | Q | 190 | 7.3 | 23 |
| 020 | Frontliner | Kick Tutorial: How to make a hardstyle kick Lesson 1: The basics | 2:06:17 | 249k | 2012 | L | 104 | 19.9 | 83 |
| 021 | Adam Neely | 7:11 Polyrhythms | 12:18 | 1.5M | 2019 | C | 142 | 13.1 | 39 |
| 022 | Zesawa | [FL Studio] How to AUTOMATE tempo without pitching samples | 1:28 | 13k | 2017 | S | – | 0.0 | 76 |
| 023 | Cinecom.net | Billie Eilish - Bad Guy 'HEAD in WATERBAG Effect' (Adobe Tutorial) | 9:18 | 704k | 2019 | R | 172 | 8.6 | 17 |
| 024 | ADSR Music Production Tutorials | 5 Power Tips for Better Supersaws in Serum (Sound Bigger, Wider & More | 17:40 | 224k | 2017 | T | 174 | 0.7 | 49 |
| 025 | In The Mix | How To Set Your Gain When Recording | 11:41 | 186k | 2019 | M | 203 | 1.5 | 16 |
| 026 | Adam Neely | Extreme jazz fusion reharmonization | 14:17 | 1.4M | 2017 | C | 200 | 12.1 | 36 |
| 027 | RAVEOLOGIST | Hardcore kick Tutorial (process and tips) | 26:48 | 875 | 2019 | R | – | 1.0 | 26 |
| 028 | Chris Allen | Making Oscilloscope Music - Tutorial #1 (The Basics) | 6:33 | 51k | 2017 | C | 131 | 0.0 | 22 |
| 030 | Spitfire Audio | Orchestral Programming: Day One | 26:00 | 997k | 2018 | K | 126 | 5.2 | 0 |
| 032 | Au5 | 8 Crazy Things You Can Do With Serum / Au5 | 9:43 | 170k | 2020 | T | 70 | 3.2 | 13 |
| 035 | TVHomeStudio | The Art Of Mixing (A Arte da Mixagem) - David Gibson | 2:39:21 | 4.2M | 2012 | K | 123 | 3.4 | 23 |
| 039 | JC Biffro | Why are Exported Sounds Quieter in FL Studio? / Tutorial / [No BS Seri | 4:03 | 42k | 2015 | Q | 173 | 0.7 | 47 |
| 040 | Complete DJ Method | How to Use The Camelot Wheel for Harmonic Mixing While DJing | 13:01 | 130k | 2017 | C | 211 | 2.3 | 94 |
| 041 | Pierce Porterfield | Understanding Extended Chords | 3:27 | 75k | 2018 | C | 157 | 0.6 | 69 |
| 042 | ANDREW HUANG | 7 ways to make better chord progressions! | 9:09 | 380k | 2021 | T | 147 | 6.6 | 17 |
| 043 | ANDREW HUANG | This was a total gamechanger for my sound design! | 14:03 | 636k | 2020 | F | 178 | 9.0 | 16 |
| 044 | ANDREW HUANG | The most mind-blowing concept in music (Harmonic Series) | 15:06 | 1.3M | 2020 | C | 180 | 7.2 | 33 |
| 045 | Sage Audio | Top 7 FREE Vocal Effects (2021) | 15:39 | 659k | 2021 | T | 105 | 0.9 | 93 |
| 046 | Mastering․com | A complete guide to GAIN STAGING (your questions answered) | 25:14 | 605k | 2021 | M | 168 | 2.7 | 81 |
| 047 | Mastering․com | 21 mixing tips that would have saved me years | 49:15 | 1.2M | 2019 | T | 176 | 4.9 | 64 |
| 048 | Blue Mangoo Software | How oversampling distorts your sound | 45:38 | 11k | 2019 | C | 155 | 1.7 | 91 |
| 049 | FabFilter | Samplerates: The Higher the Better, Right? | 29:21 | 573k | 2020 | M | 137 | 1.6 | 56 |
| 050 | FabFilter | How to Mix in Stereo... Without Sucking in Mono (part 1) | 16:56 | 324k | 2020 | M | 153 | 0.8 | 83 |
| 051 | Mix Elite | FL Studio Tips | 10 FL Studio Tips & Tricks I CAN'T Live Without [MIND-BLOWING] | 10:32 | 325k | 2021 | T | – | 0.8 | 49 |
| 052 | Casey Connor | 42 Audio Illusions & Phenomena! - Part 1/5 of Psychoacoustics | 14:33 | 2.1M | 2020 | Q | 152 | 0.1 | 83 |
| 053 | Burn In Noise | Burn in Noise 'Masterclass' - Free Class | 2:24:55 | 9k | 2021 | L | – | 2.2 | 90 |
| 057 | Dylan Tallchief | A sneaky trick FL Studio uses to fool you | 6:01 | 123k | 2022 | Q | 166 | 4.5 | 50 |
| 058 | codacap | how I saved hundreds of hours in ableton... | 3:49 | 183k | 2022 | T | 203 | 9.4 | 94 |
| 060 | Imaginando | How to make the keys for the Max Cooper 'Resynthesis' | 5:33 | 10k | 2019 | R | 90 | 0.9 | 5 |
| 062 | RecordingStudio9 | Free iZotope Visual Mixer Plugin / Install, setup & Demo | 15:42 | 20k | 2021 | P | 124 | 1.4 | 93 |
| 065 | FabFilter | The Philosophy of Bass | 32:49 | 634k | 2022 | M | 168 | 1.7 | 74 |
| 066 | White Sea Studio | I deleted Fabfilter… | 10:31 | 167k | 2022 | P | 148 | 3.7 | 23 |
| 067 | Alex Rome | 10 Winning Sound Design Techniques in 2023 | 9:32 | 188k | 2023 | T | 131 | 12.5 | 44 |
| 068 | In The Mix | My FL Studio Template - The Best Way To Start A Project | 9:31 | 209k | 2020 | P | 208 | 0.6 | 51 |
| 069 | Ave Mcree | 7 AI apps that will make you a BETTER musician | 11:26 | 54k | 2023 | P | 132 | 6.9 | 34 |
| 070 | Scale Audio | The Last FL Studio AUDIO SETTINGS Video You'll Need / Audio Settings E | 23:19 | 20k | 2022 | R | 158 | 0.2 | 20 |
| 071 | Xander Raymond Charles | THE BEST AMP SIMS FOR METAL! (2023) | 11:18 | 18k | 2023 | T | 232 | 0.5 | 80 |
| 072 | Simon The Magpie | Every Garbage Mixer Is An Awesome Synthesizer | 18:43 | 392k | 2023 | J | 100 | 11.4 | 20 |
| 073 | Oversampled | Top FREE UNIQUE Plug-ins for 2023 (shouldn't be free) | 16:08 | 883k | 2023 | T | 141 | 13.5 | 53 |
| 074 | Hardcore Music Studio | The Ultimate Tool for Louder Mixes (Without Losing Punch) | 12:38 | 123k | 2022 | M | 160 | 2.8 | 4 |
| 075 | Brian Funk | Can't Finish Music? You Need To Do THIS! | 17:47 | 89k | 2023 | F | – | 1.1 | 3 |
| 076 | Mix Elite | FL Studio Tips | Gain Staging is a lie. Here is why. | 7:49 | 79k | 2022 | M | 170 | 8.6 | 87 |
| 077 | Plugin Alley | GENIUS Pro Saturation Mix Tricks You Should STEAL! | 5:33 | 54k | 2023 | T | 217 | 25.6 | 50 |
| 078 | jshstuff | multiband will ruin your loud master (unless u do this) | 5:51 | 196k | 2023 | Q | 165 | 2.9 | 33 |
| 079 | Baphometrix | Mixing Loud with CTZ - Epi 1 - Clip-to-Zero (CTZ) updates for 2022 | 18:29 | 82k | 2022 | F | 162 | 0.2 | 62 |
| 080 | Ummet Ozcan | Turn Your Voice Into Any Instrument with AI (Tutorial) | 12:53 | 844k | 2023 | J | 132 | 1.2 | 29 |
| 081 | You Suck at Producing | 5 Habits I Had To UNLEARN To Become A Better Music Producer | 9:00 | 228k | 2024 | T | 175 | 9.3 | 33 |
| 082 | Servida Music | The Worst Genre of Music is kinda misunderstood | 10:15 | 290k | 2024 | J | 143 | 15.2 | 77 |
| 083 | David Healey | Introduction to HISE | 40:40 | 22k | 2022 | P | 185 | 0.5 | 21 |
| 084 | TheCosmicAcademy | I HATED Mixing Until I Learned This Hack | 6:32 | 551k | 2024 | F | 194 | 13.5 | 73 |
| 085 | Misamoto Games | I made a real V8 Engine in FL Studio (again).... Here is the tutorial  | 14:55 | 43k | 2024 | J | 128 | 3.2 | 61 |
| 086 | Zion Jaymes | Synthesize SNARES that sound REAL using the power of FEEDBACK | 17:33 | 126k | 2024 | C | 171 | 2.0 | 30 |
| 087 | Mix Elite | FL Studio Tips | The Sidechain Method That's Better Than LFO Tool | 7:57 | 74k | 2022 | R | 153 | 7.8 | 83 |
| 088 | Sage Audio | 4 New Tricks for Cleaner Vocals | 8:11 | 38k | 2024 | T | 176 | 2.1 | 91 |
| 089 | Alex Moukala Tutorials | A Trick for writing Orchestral Music like the Pros | 8:22 | 254k | 2022 | R | 186 | 7.1 | 13 |
| 090 | Óscar Calmaestra | 🔴 FABFILTER Pro ► Ecualización DINÁMICA - Sidechain - MID/SIDE - COMPA | 11:36 | 216k | 2021 | P | 204 | 2.6 | 61 |
| 091 | Beats Basteln :3 | Maximize Headroom With RMSC (Free) | 5:01 | 6k | 2023 | P | 181 | 8.4 | 24 |
| 092 | XDizzle | How to Link Your MIDI Keyboard Knobs & Faders  In FL Studio🎹 | 4:28 | 39k | 2020 | R | 181 | – | – |
| 093 | Red Means Recording | Fundamentals of Rhythm for Electronic Music | 21:02 | 1.0M | 2024 | C | 152 | 3.2 | 56 |
| 094 | 🌈 Zef Parisoto 🌈 | "this is definitively better than sidechain compression" | 1:19 | 41k | 2024 | P | 186 | 6.8 | 93 |
| 095 | Au5 | This Plugin Shouldn't Be Free, But Is | 13:45 | 160k | 2024 | P | 133 | 2.0 | 4 |
| 096 | ella the catgirl | The Other Square Wave | 4:16 | 261k | 2020 | Q | 130 | 1.4 | 63 |
| 097 | Rick Beato | How Dave Natale Mixes The Rolling Stones  #rollingstones #livesound #s | 0:56 | 585k | 2024 | R | 200 | 11.6 | 97 |
| 098 | Sage Audio | The Science of Perfect Compression | 12:32 | 18k | 2024 | C | 166 | 1.7 | 89 |
| 099 | TRAELMYX | Microtonal/Xenharmonic Sequencers in Vital & Phase Plant / Tutorial | 2:29 | 1k | 2023 | S | – | 0.8 | 62 |
| 100 | GLUEUE | I tried making my own VST plugin, so you don't have to. | 9:03 | 174k | 2024 | J | 188 | 4.3 | 47 |
| 101 | In The Mix | 10 Years of Mixing Advice in 10 Minutes - Part 2 | 12:15 | 171k | 2024 | T | 200 | 3.2 | 10 |
| 102 | AP Mastering | The Clipper Plugin Scam - Were You Fooled? | 9:27 | 38k | 2024 | M | 180 | 5.0 | 26 |
| 103 | Dan Worrall | Headphones Are Not Stereo (mid side phase trickery) | 16:10 | 404k | 2021 | C | 142 | 0.2 | 81 |
| 104 | On Point Samples | PITCHING KICKS WITH ADDITIONAL PROCESSING / FL Studio Tutorial / How T | 14:18 | 33k | 2022 | R | 187 | 2.4 | 17 |
| 105 | scibot9000 | ranking all 354 free VSTs i've ever used | 6:44:47 | 49k | 2024 | T | 109 | 0.6 | 41 |
| 106 | Zion Jaymes | Synthesize Kick drums that sound REAL using the power of FM | 27:20 | 116k | 2025 | C | 172 | 8.0 | 57 |
| 107 | Sage Audio | Mastering Without Limiters - Alternatives for Achieving Loudness | 13:54 | 31k | 2025 | M | 175 | 7.2 | 84 |
| 108 | Ghost Note Audio | What is a decibel, anyway? | 16:26 | 4k | 2025 | C | 166 | 1.5 | 51 |
| 109 | Hard Academy | Tearout Cello Bass In Serum 2?! | 2:08 | 1k | 2025 | R | 189 | 0.9 | 42 |
| 110 | jshstuff | heavy distortion without losing dynamics | 6:35 | 133k | 2023 | R | 179 | 2.1 | 21 |
| 111 | Borrasca | Ring Mod Sidechaining Tutorial | 10:17 | 16k | 2021 | R | 94 | 1.4 | 3 |
| 112 | Ben Levin | The FORBIDDEN Mode | 6:01 | 13k | 2025 | C | 80 | 9.8 | 67 |
| 113 | CyberBlitz | How to DOOM Like Mick Gordon / Heavy Experimental Sound Design | 29:19 | 12k | 2025 | R | 178 | 6.1 | 40 |
| 114 | sonicstate | Baby Audio ATOMS - Unusual Physical Modeling Synth - SonicLAB Review | 22:38 | 56k | 2024 | P | 105 | 3.3 | 73 |
| 115 | Amfivolía | How To Sound Design Frogs | 59:34 | 26k | 2025 | C | 143 | 0.2 | 60 |
| 116 | Peter Speer | Scream Patch Tutorial | 3:54 | 3k | 2021 | S | – | 0.3 | 41 |
| 117 | Rob Brown | TUNE YOUR BASS DRUM QUICK & EASY! - Kick Tuning Workshop | 14:58 | 485k | 2018 | R | 127 | 1.5 | 74 |
| 118 | Jaron Lopez | Make Chords That Vibe Using The Wormhole Method | 18:13 | 622k | 2025 | C | 136 | 4.4 | 60 |
| 119 | Mixed Signals | How Limp Bizkit used an audio illusion to create this badass riff | 5:06 | 880k | 2025 | Q | 173 | 8.2 | 27 |
| 121 | Zion Jaymes | Synthesize Cymbals and Hi-Hats that sound REAL using the power of PARA | 1:05:02 | 57k | 2025 | C | 165 | 9.0 | 64 |
| 122 | Cableguys | 3 Irresistible Vocal Tricks The Pros Use To Hook You | 10:22 | 41k | 2025 | T | 152 | 7.7 | 33 |
| 123 | Virtual Riot | The curve that forever changed my mixdowns | 7:46 | 113k | 2025 | C | 217 | 3.2 | 39 |
| 124 | Official AHEE | 5 Ultimate Sound Design Techniques Using Sine Waves | 16:07 | 28k | 2023 | T | 141 | 4.5 | 31 |
| 125 | Au5 | I Invented an Audio Filter / The Ultracomb | 8:32 | 102k | 2024 | C | 127 | 3.4 | 11 |
| 126 | 9b0 | My simplified approach to complex waveguide synthesis | 7:59 | 4k | 2025 | C | 145 | 1.6 | 64 |
| 127 | UtahSirens | How to make a Thunderbolt Synth in under 60 Seconds #siren #thunderbol | 0:54 | 20k | 2024 | R | 175 | 11.1 | 96 |
| 128 | WetBadger | Veritasium's Audio Illusion But It Actually Fools You This Time | 1:59 | 156k | 2024 | Q | 136 | 3.0 | 26 |
| 129 | Woochia - Charly Sauret | Sound Design Theory: 8 Types of Audio Synthesis | 18:02 | 119k | 2020 | C | 147 | 0.4 | 71 |
| 130 | Making Music On The Computer | All Serum's Warp Modes in PhasePlant - Bend, Asym, Remap, Ring Mod, Sy | 13:52 | 6k | 2021 | R | 105 | 0.1 | 14 |
| 131 | Aradian | Phase Plant Tutorials - 44 - Softening Sync | 1:15 | 274 | 2020 | R | 139 | 0.0 | 33 |
| 132 | Music By Mattie | I tried 100 AI Music Tools… These are the ONLY ones worth using | 15:12 | 518k | 2025 | T | 222 | 19.8 | 26 |
| 133 | Projektor | I have Revolutionized Bass Synthesis for Psytrance?!! | 10:55 | 4k | 2022 | C | 206 | 1.7 | 73 |
| 134 | thoughtForm Max | MPE for Serum 2: Synthesizing Human Voices | 54:31 | 1k | 2026 | R | 95 | 0.0 | 71 |
| 135 | Swampy | HOW TO MAKE TEAROUT DUBSTEP LIKE NIMDA | 17:46 | 12k | 2026 | R | 139 | 12.0 | 59 |
| 136 | Music By Mattie | The Mathematically Perfect Compressor Settings | 7:34 | 11k | 2026 | C | 192 | 4.1 | 39 |
| 137 | AYJINPLATES | The Secret to DOOM-Style Neuro Bass in 2 Minutes (Revealed) | 2:22 | 15k | 2026 | R | – | 25.2 | 50 |
| 138 | White Sea Studio | I Found an AWESOME Compression Trick! | 11:31 | 24k | 2026 | R | 155 | 4.8 | 54 |
| 139 | Cinematic Composing | Learn to compose Cinematic Music: 1 Hour Free Course | 58:24 | 33k | 2024 | K | 141 | 9.2 | 40 |
| 140 | Posy | Small Crowd Cheering.wav | 13:44 | 161k | 2026 | Q | 83 | 10.9 | 70 |
| 141 | Letsynthesize | NIMDA,YVM3 STYLE MIXING - BRUTAL DISTORTION BUT CLEAN | 8:50 | 17k | 2026 | R | 174 | 6.6 | 31 |
| 142 | Mix Elite | FL Studio Tips | How To Get A Punchy, Clean Low End (Step By Step) | 15:40 | 42k | 2026 | T | 171 | – | – |
| 143 | Brian Gosling | Recreating DOOM's Heaviest Bass - FREE Synth Method | 9:32 | 8k | 2025 | R | 194 | 6.4 | 49 |
| 144 | Terence Boyd | Recreating the MASSIVE Periphery "Mr. God" Bass Tone | 7:45 | 7k | 2026 | R | 130 | 0.6 | 10 |
| 145 | Cure | We Made a FREE Plugin… Scream | 8:08 | 103k | 2026 | P | 160 | 0.5 | 21 |
| 146 | -LightningPigTV | Ranking Every COLORSLOP Plugin *EVER* (those "instant color bass" ones | 42:23 | 16k | 2026 | T | 149 | 12.8 | 49 |
| 147 | AYJINPLATES | The Secret to Cyberpunk-Style Acid Guitars in 2 Minutes (Revealed) | 2:10 | 25k | 2026 | S | – | 4.6 | 60 |
| 148 | TildeSounds | When Linear Phase EQ actually matters / Mixing Concepts | 15:08 | 2k | 2026 | M | 164 | 0.4 | 19 |
| 150 | Trash Sound Design | Why I can't stop making METALLIC & GLITCHY sounds with STOCK PLUGINS | 4:32 | 6k | 2026 | R | 102 | 0.9 | 14 |
| 151 | AP Mastering | Almost everyone gets these 10 things completely backward! | 20:24 | 29k | 2026 | M | 182 | 2.6 | 37 |
| 152 | Luca Bade | This feels wrong but it's why your music sounds repetitive | 9:25 | 29k | 2026 | C | 170 | 4.1 | 67 |
| 153 | Tonepusher | how to make Mick Gordon's BFG DIVISION SYNTH LEAD | 6:57 | 12k | 2024 | R | 113 | 14.8 | 51 |
| 154 | AWAKEND | I produced 1100 songs and learned this | 20:53 | 177k | 2026 | T | 242 | 10.4 | 87 |
| 155 | Gonkee | The Math Behind Music and Sound Synthesis | 12:06 | 693k | 2021 | C | 131 | 0.1 | 89 |
| 156 | Score Circuit | Why composers must learn the overtone series | 6:45 | 110k | 2023 | C | 156 | 8.3 | 36 |
| 157 | Patrick Reynolds | Math of Musical Scales, Part 1 of 3 | 13:51 | 107k | 2020 | C | 161 | 0.6 | 39 |
| 158 | superjoebob | BENDY FL Studio Piano Roll bends in VST instruments NEW v.0.993 May 20 | 3:48 | 25k | 2021 | S | – | 0.0 | 95 |
| 159 | David Bruce Composer | How to Write a Great Melody (Over Chords) | 18:49 | 1.7M | 2022 | T | 154 | 5.6 | 54 |
| 160 | Michael Keithson | How to write interesting chord progressions | 25:10 | 266k | 2026 | C | 176 | 2.1 | 71 |
| 161 | Nothin' Much | FL Studio 20 - Automate VST Parameters in Patcher | 0:49 | 1k | 2022 | S | – | 4.9 | 17 |
| 162 | Venus Theory | FM Synthesis Explained: A Musician's Guide To FM 🔥 / feat. Kilohearts  | 23:41 | 187k | 2021 | C | 159 | 0.8 | 27 |
| 163 | Signals Music Studio | Recreating The Impossible Rhythm Illusion In "The Odyssey" Soundtrack | 8:44 | 1.8M | 2026 | Q | 172 | 7.4 | 70 |
| 164 | Scotricc | FM Ratios are not so hard | 14:49 | 71k | 2025 | M | 132 | 6.3 | 21 |
| 165 | Astrobear Music | Physical Modeling Synthesis Pt. 1 | 21:07 | 8k | 2024 | C | 152 | 0.4 | 10 |
| 166 | Astrobear Music | Exploring Organic Resonances in Synthesizers / Sound Design Tutorial | 14:45 | 2k | 2024 | C | 141 | 1.0 | 10 |
| 167 | SIIK | Designing Cymbals in FL Studio (Adapting Zion Jaymes’ Technique) | 5:14 | 3k | 2025 | R | 210 | 3.4 | 50 |
| 168 | Jaron Lopez | Make Chords That Vibe Using The Wormhole Method (Episode 2) | 22:57 | 351k | 2026 | C | 135 | 2.4 | 76 |

---

## Appendix B — per-video notes

One entry per analysed video, in playlist order: topic, how it teaches (structure, examples, analogies, demos,
listening moments), hook and pitch, pacing, on-screen text and visuals. Timestamps are where to look; quotes are
kept short.

### #001 zSHANTiHvy0 — Hardcore Kick Theory 001: Punch, Tail, Sidechaining, Routing — christopherjbrown (14:30, 38k views, 2014)
- Topic: hardcore kick layering (tail + punch), FL mixer routing, sidechain between layers.
- Teaching: unscripted DAW walkthrough, one build from sine to finished kick. Steps: Microtonic sine -> pitch env ("turn it all the way up and you get zapped" 1:41) -> routing -> distortion/EQ -> sidechain punch vs tail. One analogy: EQ "think of it as a spike ... or a dip" (2:21). Admits "a lot of people don't think of these things, I didn't realize you could do that" (4:28).
- Hook/pitch: community request ("somebody asked me about sidechain compression and punch") + agenda list (0:00-0:40). No payoff preview.
- Pacing: 100 wpm, long silent tweaking stretches; ends "make the kick your own" (13:39).
- Listening: hears each change but rarely A/B with a named target.

### #002 EhD_rC6W080 — The most complete mixdown tutorial ever (Tutorial Tuesday S2) — ARTFX (58:59, 125k, 2014)
- Topic: glitch-hop mixdown built around drums and bass: target peak (-6 dB headroom for mastering), sub vs mids on a bass group (frequency splitter), multiband dynamics, stereo width on highs only, sidechain, glue compression, FX blend, volume automation for impact, master saturation.
- Teaching: states a measurable goal at once: "right now it says -1.15 dB... I want to get that down to about -6" (0:42). Names the reason for the approach: "the drums and the bass are the most important part of this track" (2:02), so mix up from them (solo drums + bass 2:43). Explains club mono with a physical reason: "everybody needs to hear the same thing regardless of where in the room they are" (6:08). Many on/off listens (86 [Music] tags) but much unscripted tweaking.
- Hook: none beyond the series frame; 22 s of music then "hey guys". Ends with 5 min of forum/community advice (53:10).
- Pacing: 96 wpm, 0.8 cuts/min, 59 min single take. Live-session format: useful order of operations, low density.

### #003 5YOrH_nNSxs — 3 tips for a louder mix — ADSR / Echo Sound Works (20:49, 138k, 2016)
- Topic: perceived loudness: RMS/LUFS vs peak, aux-bus parallel processing, low-cut EQ to clear buildup.
- Teaching: numbered list (3 tips) with recap at 15:11. Reframes the myth: "I don't care about clipping anymore ... easy fix, you just turn something down" (2:00). Perception explanation: transient makes "the ear think the whole sound is loud ... why we use explosions and white noise hits ... film trailers" (3:01). Reference: A/B against a Chainsmokers track and genre LUFS targets (6:11-7:37). Bus on/off A/B (10:04, 13:09 "there's the difference"); solo build-up of lows (16:31-17:12).
- Hook/pitch: names the confusing topic, lists what Google says (compression, saturation, limiting, Ozone), then personal struggle "my mixes just were super quiet" (0:00-1:40). Promise = 3 tips. Pitch arrives at 1:40.
- Pacing: 174 wpm talk but long music stretches (21 [music] tags). Sports metaphor aside (1:20).

### #004 tNaxgIW6jyc — How to make Psytrance kick & bass — Harmonic Rush (25:25, 92k, 2015)
- Topic: psytrance kick (Sonic Charge/Kick plugin), rolling bass (Sylenth), render-to-sampler, acid lead bonus.
- Teaching: preset-recipe walkthrough, values read aloud ("put the sweep on 0.60", "3.68 for the decay"). No why. Bonus acid section (19:22).
- Hook: 20 s music, then "I'm doing a tutorial right now ... finally" + agenda + apology for no mic/screen capture (1:20-1:40). Presets offered.
- Pacing: 113 wpm, many silent stretches. Weak example of "settings dictation" teaching.

### #005 hQGc02wqOVk — Logic Reverb Parameters (PlatinumVerb) — Point Blank / Ian Sherwin (13:36, 25k, 2011)
- Topic: algorithmic reverb parameters: early reflections, pre-delay, room size/shape, stereo base, spread, low ratio, crossover, high cut, diffusion, reverb time.
- Teaching: one parameter at a time on one sound (lead stab), each heard in isolation: ER only first (1:48), "you can hear ... just one of them" (2:08). Tempo-sync formula 60,000/BPM for pre-delay (3:09). Physical why: highs are absorbed faster so tail "gets duller and duller" (7:54-8:15). Analogy "imagine two virtual microphones" for stereo base (5:32). Ends in context of track (11:59).
- Hook: credentials (La Roux, Primal Scream) + course plug, then plain promise (0:00-0:40). Chapters = parameter names.
- Pacing: 149 wpm, calm, every parameter followed by a listen. Good model for "parameter tour with a physical reason".

### #007 yYbL8ysXx3o — 7 Producer HACKS in 5 MINUTES — Asher Postman (5:19, 759k, 2018)
- Topic: FL tricks: reverse reverb swell, NewTone formant, volume-sidechain via automation, Edison blur, LFO volume.
- Teaching: zero intro; first words are an action ("we're going to grab the first word of this vocal" 0:00). Each hack ~30-40 s: do -> "now it should sound like this" -> next. No theory.
- Hook: none spoken; title promise (7 in 5 min) is the hook; density is the pitch. Highest view/like ratio in batch (43k likes).
- Pacing: 125 wpm but fast edit; CTA only at end (5:14).

### #008 7TqTPdl7KmY — This Tip Helped Me Understand Compression — Zen World (13:24, 105k, 2018)
- Topic: setting attack/release by ear: threshold low, ratio high, makeup off, then sweep attack until transient "click" appears.
- Teaching: the "exaggerate first, then dial back" method. Core analogy: compressor = automatic volume automation, "like moving this up and down every time the sound gets too loud" (0:40). Kick (1:06), drum bus (5:39), vocals/sax (8:56). Common beginner mistake named: makeup gain left on (1:20). Listening directions: "look out for that click" (2:01), "on your right ear you're gonna hear the shaker" (7:17). Before/after "old kick / new" (5:09).
- Hook: provocation "you're just like everybody else that says they know how to compress" (0:00) + mentor trick "changed my compression game forever" + "also works for reverb, delay" (0:00-0:40). Pitch in 40 s.
- Pacing: 170 wpm, 235 words in first 60 s (fast, energetic). Ends with humility: "not for everybody" (12:11).

### #009 _jsLYNldvyA — How to loop a sample like an infinite note — Yajo (4:17, 84k, 173 subs, 2016)
- Topic: Edison loop points + "tune loop" for seamless sustain.
- Teaching: problem-first. Plays the bad version ("sounding a little bit like this" 0:00) vs the goal, then one linear recipe with keyboard shortcuts; musical application at 3:04.
- Hook: "Are you sick and tired of your samples not being able to loop ... sounding like this?" + audio of the problem (0:00-0:23). Tiny channel, 84k views: specific problem title = search demand.
- Pacing: 147 wpm, jokey asides; done in 4 min.

### #011 eCIxv1ETdb4 — The Sound of Loopers — Zen World (14:16, 30k, 2018)
- Topic: "sound-alike" recipes (supersaw, dirty bass, metallic growl, vocal-chop lead) in Serum, referencing Martin Garrix & Loopers "Game Over".
- Teaching: recipe per sound with brief why ("bandpass ... just focusing in on one frequency" 1:40; knocks are separate samples, "a lot of people hear the bass and think it's part of the bass" 5:03). Mouth imitation as demo (6:04).
- Hook: artist + track name, tool, then sales plug before any content (0:40). Weak: pitch is "sound like X", plug delays value.
- Pacing: 181 wpm, 224 words in first 60 s.

### #012 YSKAt3pmYBs — How to Imitate a Whole Lot of Hollywood Film Music in Four Easy Steps — Scott Murphy (10:12, 3.0M, 2015)
- Topic: chord-pair "formulas" (major/minor triad + root distance) and their film associations (evil, sad, heroic, space).
- Teaching: removes jargon entirely: triads as numbers "easy as 4-3" / "3-4" (1:41); "it's like moving on a game board" (1:00, 3:22). Zero prerequisites: "you don't have to read music ... you just have to be able to count" (0:20). Then a table of 10 formulas + many short film-style examples (5:19-9:41, mostly music). Honest hedging: "not every mysterious movie moment uses minor-two-major, but quite a lot" (4:43).
- Hook: title read aloud + emotional promise ("sounds evil sad heroic exotic or outer spacey ... ridiculously easy") in 20 s. Step 1 starts at 0:30.
- Pacing: 93 wpm, deliberate; half the runtime is listening examples. Joke ending "step five of four" (10:02). 125k likes: top performer of the theory set.

### #013 Ppplsiz4gQ8 — Infected Mushroom: Making Psytrance — Sound On Sound (19:01, 198k, 2017)
- Topic: artist studio session: vocal manipulation (Manipulator), I Wish plugin, drum refs, signature "explosion". No subtitle track; Whisper of the opening 7 min: narrator sets the scene in 30 s ("described as the godfathers of psychedelic trance" 0:00), then the artists play the track and walk its layers in order (kick and bass, guitars recorded "one by one because we're really bad guitarists" 1:38, gating). Informal, no explanation of why.
- Hook: magazine documentary format; chapters per plugin/technique.

### #014 Stvc9zR3-KA — The "HyperGrowl" | Serum — Au5 (13:34, 660k, 2018)
- Topic: resampling a unison square repeatedly into a wavetable, then filter/flanger/LFO growl.
- Teaching: one coined technique name ("what I like to call the hyper growl" 0:00) = memorable handle. Constraint framing: "exclusively Serum, no preset wavetables, no sample importing ... different unique sound each time" (0:20). Explains what the ears hear: "more notches in the frequency spectrum creating a softer and more watery effect" (1:20). "Sweet spot" listening (4:04). Variation section (9:29) + demo at end (11:54).
- Hook: 10 s music demo, name, promise; instructions begin by 0:30.
- Pacing: 103 wpm, calm, scripted-sounding imperative steps.

### #015 IabpePDNXjg — 6 Tips and Tricks You Need To Know (FL) — Vories (7:01, 629k, 2018)
- Topic: vocal delay ducking via Peak Controller, de-pop slices, kick vs ride timing, realistic piano velocities, resonance sweep EQ.
- Teaching: NO voice: music bed + on-screen text captions carry the lesson (chapter titles are the captions, e.g. "And please. Don't smash the notes" 4:40). Silent screen-recording format.
- Hook: none spoken; numbered title + creator brand ("6 Broducer tips").
- Notable: proves text-led silent tutorials can work, but no explanation of why.

### #016 ZjWSsfLYS8w — Tricks To Make Your 808s More Interesting — Servida (8:18, 1.9M, 2018)
- Topic: 808 as melodic instrument: tuning (detect pitch, then train your ear by playing the note on a piano), root-note placement on strong beats, slides, ghost-note cutoff trick, sidechain.
- Teaching: builds a beat live, then reframes: "the 808 is not a drum, it is a melodic instrument" (1:21) = core reframe line. Gives the lazy tool and the ear-training way ("I would just play a note on the piano ... that's good ear training" 1:41). Theory why: "root note ... strongest note harmonically" (2:41).
- Hook: friendly intro + beat-making as the hook (sample fun "it's like a Halloween thing" 0:00); lesson starts 1:21. Long silent production stretch first.
- Pacing: 161 wpm; personality-driven.

### #017 o5IE-k9KFz0 — I Read The FL Studio Manual And Learned This — Servida (1:49, 126k, 2018)
- Topic: hidden FL shortcuts (brush shift, Ctrl+G, color-group slides, Alt+F flams, automation for 3rd-party knobs, underlined hotkeys).
- Teaching: "did you know if you hold shift ..." (0:20) repeated device; each tip 10-15 s.
- Hook: honest confession "I'm running out of stuff to teach you ... so I read the manual" (0:00) = premise hook in 15 s.
- Pacing: 246 wpm, fastest in set, ends on joke CTA ("if you didn't like this video, leave" 1:43).

### #018 h0E6_zKFTvA — Sample Magic Boost introduction — Sonic Academy (5:49, 4k, 2017)
- Topic: product tour of a 4-knob mix-finaliser (multiband compress, color EQ smile, stereo, limiter).
- Teaching: developer explains each control's hidden DSP ("one knob ... adjusting the threshold for multiple bands" 1:00). Few listening moments. Low views: product-tour format without a problem.

### #019 o4jgPdGrZYI — SUBHARMONIC Music (Anomalous Low Frequency Vibration) — Adam Neely (8:40, 364k, 2016)
- Topic: undertone series, Mari Kimura's subharmonic violin, missing fundamental.
- Teaching: mystery frame: "what I'm about to show you appears to violate the laws of acoustics" (0:00) -> demo -> history -> theory (overtone series as multiples, then "what if you divided the fundamental?" 2:21) -> admits the limits "nobody truly understands why it happens" (5:31) -> missing-fundamental demo with spectrum "you can hear that fundamental C even though it doesn't exist" (6:31). Analogies: "as if you could talk an octave lower without studio effects" (1:20), "like being colorblind to it" (7:12, flags "might not be the best analogy").
- Hook: impossible claim + immediate demo in 10 s, self-deprecating ("as totally underwhelming as that was").
- Pacing: 190 wpm, dense, jokes and corrections left in (name mistake 0:40).

### #020 gMt8U77GMKk — Hardstyle kick lesson 1 (live stream) — Frontliner (2:06:17, 249k, 2012)
- Topic: hardstyle kick: clean low-frequency base, distortion tail, EQ "annoying frequencies", groups, punch layer.
- Teaching: live stream, unscripted; principles scattered ("the most important part is the low frequency" 1:41; "everything you hear you can bounce and use" 61:07, 80:29). Camera sound must be muted to play audio: long silent sections.
- Hook: none; "welcome to my live stream ... dog barking" (0:00). Value comes from artist authority.
- Pacing: 104 wpm with 62 [music] tags; poor density. Long-form stream = reference, not a model.

### #021 U9CgR2Y6XO4 — 7:11 Polyrhythms — Adam Neely (12:18, 1.5M, 2019)
- Topic: how to feel and play 7 against 11; pulse, counter-pulse, composite rhythm, pulse-agnostic listening.
- Teaching: question + live performance (0:00 "how would I snap seven evenly spaced beats?"), then "how did I do that?" Simplify first: polyrhythm in seconds, 3 every 3 s vs 4 s, LCM 12 s (1:08-1:29) before music units. Grid tables (3:10), composite rhythm + language mnemonics (5:21), perception question "are you hearing this as ..." (6:23). Practical counting trick: odd groups as 2+2+2+1 "like counting to four except the fourth beat is a lot shorter" (9:27-9:47). Callback: background music has been in 11/4 the whole time (10:28).
- Hook: challenge question + do-it-first demo. Meme premise (7-Eleven).
- Pacing: 142 wpm; music beds hold every example.

### #022 WGvHLe6v3eM — [FL] Automate tempo without pitching samples — Zesawa (1:28, 13k)
- Topic: FL "switch realtime stretching for all audio clips" macro + tempo automation.
- Teaching: silent, on-screen captions only, one instruction per caption every 3-5 s (OCR: "Double click on your sample", "Right click on Time", "Type in the correct BPM" 0:00-0:33; text on 76% of frames). No why. Desc: "if the tutorial is a little bit fast, pause it".

### #023 UMabSjMcWt8 — Billie Eilish "Bad Guy" head-in-waterbag effect — Cinecom (9:18, 704k)
- Adjacent (video VFX, not audio). Reference for format: sponsor in the first minute, behind-the-scenes failures as story ("we lost count, it failed way too many times" 1:26), then 3 techniques escalating (Premiere -> rotobrush -> Mocha). 8.6 cuts/min, 16 cuts in first 60 s, vlog energy.

### #024 KnbAOrM62Ks — 5 Power Tips for Better Supersaws in Serum — ADSR / Echo Sound Works (17:40, 224k, 2017)
- Topic: supersaw: plain saw not complex wavetable, unison/detune/blend, sub + noise oscillator, FX width, warp modes, global unison.
- Teaching: diagnosis first: "the number one reason ... is you're doing too much" (0:20); contrast with Sylenth's limited controls (0:40). Each tip has a why ("moving through wavetable positions ... it's not going to be a cohesive" 2:01). Numbered tip title cards (OCR "TIP#1 CHOOSING THE RIGHT WAVEFORM" 1:20, "BONUS TIP #6" 13:44).
- Hook: "I get this question a lot" + root-cause claim in 30 s.
- Pacing: 174 wpm; 0.7 cuts/min (one long screen recording) but title cards mark sections.

### #025 g9kEekgKdqE — How To Set Your Gain When Recording — In The Mix (11:41, 186k, 2019)
- Topic: recording level vs noise vs tone vs "confidence".
- Teaching: controlled experiment: two identical mics/cables, one loud one quiet, same performance (0:40-1:21), loudness-matched with a meter (1:41-3:04), then noise boosted +30 dB and compared ("I truly cannot hear a difference" 4:25). Honest result: myth partly busted, tone difference subtle, invites viewer judgment ("let me know in the comments what you hear" 6:26). Homework: "record your voice very low and high, compare at the same level" (5:45). Third point is psychological (big waveform = confidence 9:09).
- Hook: question + agenda of 3 things + "I've got loads of experiments and sound demos" (0:00-0:20).
- Pacing: 203 wpm, 1.5 cuts/min, meters on screen (OCR LUFS, loudness range).

### #026 JXfQsHT5c30 — Extreme jazz fusion reharmonization — Adam Neely (14:17, 1.4M, 2017)
- Topic: reharmonising a pop chorus: diatonic subs, non-cyclic progressions, extensions, tritone sub, chromatic bassline/melody-bass technique, when to stop.
- Teaching: one melody (Shape of You) reharmonised again and again, each step heard sung over new chords (1:40 onward) = constant variable, changing one thing. History first (Dirty Loops, hard bop standards 0:20-1:20). Anticipates viewer objection in a skit voice: "ok so it's jazzy but I still don't understand why would you pick certain chords" (8:09). Ends on taste/intent and reading hate comments (11:35-12:37, on screen).
- Hook: plays his own over-chorded cover, then "how would you ... and more importantly why would you" (0:00).
- Visuals: 12.1 cuts/min, chord names and lyrics with chord symbols on screen (OCR "Dm9 | Dbmaj7(#5)" 7:39), memes ("SIMPSONS DID IT" 0:41).

### #027 g0bFUtpTV8A — Hardcore kick tutorial (process and tips) — Raveologist (26:48, 875 views) — no subs, video blocked; desc: "a lack of tutorials with commentary". Whisper of the opening: apologetic start ("if I stutter at all" 0:00), mic muted for long stretches, steps with little why (low cut at 96 Hz 1:16, OTT at 31% 3:21), admits "I don't know how to explain it" (5:23). Counterexample of an unscripted walkthrough.

### #028 m9qCwH2WNq4 — Making Oscilloscope Music #1 — Chris Allen (6:33, 51k)
- Topic: XY oscilloscope music: left = X, right = Y; sine pair phase -> circle; panning/ratios -> shapes.
- Teaching: one rule stated up front (0:20-0:41) then shown on two scopes; honest "I'm not an expert". Practical template tip.

### #030 wtwQMlB1Gus — Orchestral Programming: Day One — Spitfire / Christian Henson (26:00, 1.0M, 2018)
- Topic: from a piano sketch to an orchestral mock-up: string sections as 5 voices, longs vs shorts, CC expression, ostinato, pizzicato, woodwind melody lines, brass, voicing restraint.
- Teaching: fear-removal opening: credentials then vulnerability ("I don't read music ... I started crying" 0:00-0:41), "closed fortress" myth -> "no rules" (0:41-1:41). Demo-led: piano guide, then replace piano voice by voice, listening each time. Physical reasons per family: strings can sustain forever, winds must breathe (6:12, 14:00). Jargon defined in passing ("ostinato ... a repeating very simple rhythmic pattern" 10:04; "expression ... basically volume" 7:13). Closing values: "don't try to be someone else" (23:03). Book recs.
- Pacing: 126 wpm, 31 music tags: half listening. Talking head + DAW, 5.2 cuts/min, no on-screen text.

### #032 iS_k0XDmEOk — 8 Crazy Things You Can Do With Serum — Au5 (9:43, 170k, 2020)
- Topic: drum synthesis, sample manipulation, dual filters, phase transfer, harmonic masking, realtime squarify, wavetable capture, stereo wavetables.
- Teaching: show-don't-tell montage, 70 wpm (lowest talk), 1 min per item; title cards per item (OCR "PHASE TRANSFER" 4:10). Visual gag at 0:21 ("hold up, something needs to change"). Masterclass upsell at end (8:59).
- Hook: "eight crazy things you may or may not have known" in 10 s.

### #035 TEjOdqZFvhY — The Art of Mixing — David Gibson (2:39:21, 4.2M, 1990s VHS re-upload)
- Topic: whole mixing framework: imaging between speakers; volume = front/back, frequency = up/down, pan = left/right; every processor mapped to that 3D picture; styles of mix; dynamics created in the control room.
- Teaching: ONE visual metaphor system used for everything: sounds as coloured spheres in a 3D box between the speakers (built 10:19-30:00). Grounds it in perception: "there's actually no sound between the speakers ... your brain's there" (12:00-13:01); "high frequencies appear higher" + home test "check it out on your own system" (18:07-18:27). Rules of thumb with reasons ("chainsaw louder than flute at the same level" 45:33; "most beginners can't hear ratio differences ... 4:1 is a good place to start" 53:16). Course roadmap up front (0:27-2:08).
- Hook: series roadmap; promise "what makes a great mix". Corny skits (8:07, 38:00) for recall.
- Notable: oldest, longest and among the most viewed: a coherent mental model beats production value. 128 music tags.

### #037/038/057/059 Dylan Tallchief (converter, Jukeblocks site, FL trick, loop-to-track) — devlog/product videos; 037 FRq3KxqrVGU (14:59, 145k): "they said it couldn't be done" hook (0:00), proof by side-by-side DAW comparison (1:00-1:40), Reddit screenshot "not possible :(" as on-screen hook (OCR 0:00). 038 -LHY6FLajxI (11:23, 143k): product tour, 196 wpm. Adjacent: shows "problem screenshot" hook.

### #039 GkiRs3oufLo — Why are exported sounds quieter in FL? — JC Biffro (4:03, 42k, No BS Series)
- Topic: FL disk-recording gain offset and how to compensate.
- Teaching: personal puzzle ("that doesn't make any sense ... I've done it exactly how I should" 0:20-0:40), asked the forum, gives manual link on screen instead of explaining, A/B mixer vs export (2:42). Subscribe overlays heavy (OCR).
- Hook: "why" question title = search query.

### #040 gxq36qom2LI — How to Use the Camelot Wheel — Complete DJ Method (13:01, 130k)
- Topic: Camelot codes; same key, +/-1 number, A<->B, energy boosts (+1/+2 semitone, +7), diagonal mixing.
- Teaching: part 3 of a series; separates "how to use" from theory ("if you want the theory, see the last video" 0:20). Analogy: "think of the numbers ... like the hours on a clock" (2:41). Techniques named with on-screen rule cards (OCR "ONE UP/DOWN & SAME LETTER" 3:03, "4 BASIC TECHNIQUES" 5:52). Caveat: "rely on your ears" (6:24). Text on 94% of frames; animated wheel graphics.
- Pacing: 211 wpm (dense, scripted VO).

### #041 IaC_ECpcTbE — Understanding Extended Chords — Pierce Porterfield (3:27, 75k)
- Topic: 9/11/13 chords as scale degrees 2/4/6 an octave up.
- Teaching: reframe "what if I told you we could extend a musical scale?" (0:00), visual: scale duplicated an octave up and renumbered (0:40). Anticipates objection "I know what you're saying, that G is not a 9, it's a 2" (1:00) and answers with sound: same note name, different "real estate on the frequency spectrum" (1:21). Kinetic captions (text on 69%; "BIG ASS CHORDS" 0:25, "hear me out" 0:52), tuner overlay. 157 wpm, 3.5 min: compact concept video.

### #042 rUwh459aGfo — 7 ways to make better chord progressions — Andrew Huang (9:09, 380k, 2021)
- Topic: passing chords, repetition with variation, less-is-more, voicings/inversions (shell 2-note), extensions/suspensions, non-diatonic chords.
- Teaching: start from the plainest example possible (A to B, two chords 1:00) and transform it step by step, playing each version on guitar. Jargon defined in one clause ("a passing chord is just a shorter chord in between the main chords" 1:21). Honest aside text cards (OCR 7:04 "OUCH, SO OUT OF TUNE"; 8:35 caption explains why he stayed in key).
- Hook: 30 s comedy cold open (space-station skit, food cubes) then series name "Theory Thursday", then viewer question "something I used to struggle with myself" (0:40).
- Pacing: 147 wpm, 6.6 cuts/min; 17 music tags.

### #043 GXQHiozYGTE — This was a total gamechanger for my sound design — Andrew Huang (14:03, 636k, 2020)
- Topic: "pure sound design sessions" (play without a song), record everything, record through effects, resample, start from init patch.
- Teaching: mindset video with tips embedded as cards (OCR "TIP #1: RECORD EVERYTHING" 1:45, "TIP #3: DON'T BE AFRAID TO RECORD THROUGH EFFECTS" 4:19). Admits former bias: "I completely 180'd ... a little bit closed-minded" (0:00), names the viewer's objection "does that sound pointless?" (0:20). Ironic line "music is made of sounds, did you know that?" (5:17).
- Hook: confession/reversal + objection in 25 s. Sponsored modular (3:10).

### #044 Wx_kugSemfY — The most mind-blowing concept in music (Harmonic Series) — Andrew Huang (15:06, 1.34M, 2020)
- Topic: harmonic series: integer multiples, string modes, timbre = harmonic balance, filtering instruments down to the fundamental, additive synthesis, chords from the series, consonance ratios, equal temperament vs just ratios (cents).
- Teaching: superlative + personal reveal ("never encountered this concept until I was 18" 0:00-0:20), then "have a listen" to the series itself (0:20). Builds in strict order (desc: "watch all the way through ... everything builds on what came before"). Demos: string diagram (1:34), pluck position changes tone (2:21), guitar vs clarinet same note then both filtered to identical sine "if your mind isn't blown yet" (3:01-4:02), add harmonics one by one = major chord (6:04), equal temperament vs just interval A/B "let's have a listen to the subtle difference" (12:16). Real-world ties: old strings sound worse (7:45), pick scrape (8:05).
- Pacing: 180 wpm, few cuts in DAW parts; each claim followed by a sound.

### #045 6o4Y4KAVL9o — Top 7 FREE Vocal Effects (2021) — Sage Audio (15:39, 659k)
- Topic: free EQ, tuner, doubler, saturator, compressor, reverb (Supermassive), delay (Freak Echo) + full chain.
- Teaching: formula per item: category -> pick -> what controls do -> "Let's take a listen" (repeated 8 times) -> next; final chain demo (13:00). Monotone read VO, 105 wpm, text on 93% of frames (plugin UI + title cards "TOP 7 FREE VOCAL EFFECTS" 0:06). Ad for mastering service before item 1 (0:28).
- Hook: list promise + what each segment will contain (0:00-0:20). Search-driven listicle (high views, low teaching depth).

### #046 Tq5lDHCKt84 — A complete guide to GAIN STAGING (FAQ) — Mastering.com / Dylan Pines (25:14, 605k, 2021)
- Topic: gain staging as pre-mix level setting; gain vs volume; region gain; sweet spot 0 dBVU = -18 dBFS; VU vs peak meters; clipping, when/which tracks, MIDI, gain automation.
- Teaching: FAQ structure: each chapter is a viewer question (chapter list = 12 questions). Myth correction "gain staging does not equal volume balancing ... a common misconception" (2:01) with on-screen statement cards (OCR "Gain and volume are not the same thing" 2:22, "Gain is how loud a track is before any processing" 2:40). Rule of thumb: "the more plugins a track will use, the more it matters" (19:02). Hedge "not a hard and fast science" (9:28).
- Hook: "one of the most controversial ... most misunderstood" + "by the end you won't have any confusion" (0:00-0:40), then lead magnet (cheat sheets 0:40-1:20).
- Pacing: 168 wpm, text on 81%.

### #047 dO1OOzfGmLQ — 21 mixing tips that would have saved me years — Mastering.com / Dylan (49:15, 1.16M, 2019)
- Topic: busing, stereo slapback, two-reverb depth (ambience + effect), references, serial compression (3 x 3 dB), volume balance first, mono, gain staging, trust ears, fast automation, shortcuts, save versions, pan automation, feedback, nudging, quantize strength, recording quality, breaks, mix in context, active listening.
- Teaching: hindsight frame "tips I wish someone had told me ... time capsule" (0:00). Each tip as "aha moment" + brief why + demo; links out for full tutorials (1:21). Analogies: bus "like a school bus picks up all these kids" (2:02); "if a song is 100% stereo all the time then it's 0% stereo" (28:44); Incredibles quote (29:04). Numbered "TIP #5" cards (OCR 11:05), definition cards (OCR 2:05 "A bus is when you change the output of all the tracks of a single instrument to one aux track"). Stock-image jokes ("I couldn't find any stock images of broken records" 13:50).
- Pacing: 176 wpm, 49 min but chaptered; 4.9 cuts/min.

### #048 l0CsAqCtZXo — How oversampling distorts your sound — Blue Mangoo (45:38, 11k)
- Topic: oversampling side-effects: latency, transient smearing/pre-ringing, HF loss, filter transition band trade-offs, aliasing.
- Teaching: forum question as premise (0:00), impulse as test signal ("same volume at every frequency" 3:01), code on screen, analyser zooms, calculator for ms. Expert but rambling ("I'm gonna get Google out" 12:10), no audio for parts ("screencasting software isn't set up" 19:16). Low views: counterexample (good content, no structure, no listening).

### #049 -jCwIsT0X8M — Samplerates: The Higher the Better, Right? — FabFilter / Dan Worrall (29:21, 573k, 2020)
- Topic: Nyquist, why 44.1/48 represent audible band perfectly, why non-linear processing (saturation, compression) creates aliasing, oversampling vs high project rate, stacked non-linear stages, filter steepness at 44.1 vs 48.
- Teaching: myth question title. Analogy then break the analogy: SD vs HD video (0:22-1:04) "might seem like it should yield as big an improvement ... but it's not quite as simple". Sets up the intuitive wrong conclusion visually (10 kHz sine looks jagged 1:50, "it seems logical to conclude" 2:10) then disproves it: "only one mathematically correct curve" (2:52). "Golden rule" stated (3:58). Honest about own hearing (4:45). Measured tests with sweeps on analyser (8:05-10:16), audible pitch-bend aliasing demo "sweep in the wrong direction" (13:10), real guitar chain (17:06), conclusion rewrites the title (28:04).
- Style: fully scripted dry British VO, 137 wpm, pros/cons slide (OCR 5:26). Gold standard for myth-busting a technical idea.

### #050 spaqBr-cCFw — How to Mix in Stereo... Without Sucking in Mono (part 1) — FabFilter / Dan Worrall (16:56, 324k, 2020)
- Topic: mono compatibility: where mono happens, Blumlein/level-only panning, mono sum +6/+3 dB, pan laws (and why changing them doesn't help), arrangement and panning, mid-side, goniometer, effects returns in mono.
- Teaching: opens with the viewer's objection "why should I care? who listens in mono in 2019?" (0:00) and answers with concrete scenarios (social feed, bar PA 0:20). History-first (Blumlein 0:42). Predicts the wrong fix: "at this point you may be thinking 'just change the pan law!' Actually this won't help" (4:30), then shows why with pink noise panning. Goniometer visuals (10:01). Practical rules for reverb/delay returns (13:21-15:42).
- Style: scripted, dry humour, 153 wpm, text on 83% (DAW + analyser), 0.8 cuts/min.

### #051 3Ke0FmzjfCU — 10 FL Studio tips I can't live without — Mix Elite (10:32, 325k) — no subtitles; Whisper of the opening 7 min (YouTube served a German auto-dub, so wording is translated): one-line intro "Max from FL Studio Tips... 10+ tricks I use all the time", first trick starts at 0:11 with a concrete task (sidechain reverb on a vocal), each trick 30-60 s: problem -> clicks -> "before" vs after; "a pretty cool alternative to Peak Controller" (0:59) = tells you what it replaces. Numbered tip title cards (OCR "1. ANY SAMPLE TO AUTOMATION" 0:31 ... "5. PRESET TO SAMPLE IN 1 CLICK" 4:12); chapter titles are punchy outcomes ("Reverse + Reverb + Reverse = BOOM").

### #052 OiW8gzBGz1A — 42 Audio Illusions & Phenomena (Psychoacoustics 1/5) — Casey Connor (14:33, 2.1M, 2020)
- Topic: binaural beats, Shepard/Risset pitch & tempo circularity, tritone paradox, combination tones, missing fundamental, otoacoustic emission.
- Teaching: listening-first; every item = set-up sentence -> "listen" -> explanation -> twist. Builds expectation then breaks it: beating explained as physics (1:00-1:40) "nothing surprising", then split tones to each ear, beating remains "purely psychoacoustic ... produced by your brain" (2:01-2:21), then high frequencies don't beat (2:41). Listening instructions as UX: "use headphones", "be ready to turn it up/down" (0:28-0:41 on-screen), desc warns to disable audio enhancement. Ties to practice: missing fundamental "exploited by mix engineers to make music more listenable on cellphones" (12:18). Cultural note on tritone paradox (7:12).
- Hook: definition + full menu of 42 illusions scrolling (0:00-0:17) + playback warnings. 
- Visuals: static slides/spectrum (0.1 cuts/min, text 83%). Shows: big views come from the sound itself, not editing.

### #053 RIL190q2bVM — Burn in Noise Masterclass free class — DM7 Academy (2:24:55, 9k) — Portuguese with burned-in English subtitles (OCR), no subs track. Live-class format; intro is hosts thanking attendees for 7 min. Counterexample of pacing.

### #057 1foFELvN8Uw — A sneaky trick FL Studio uses to fool you — Dylan Tallchief (6:01, 123k, 2022)
- Topic: FL's circular pan law (-3 dB at centre) explains "why is my sample quieter in the sampler?".
- Teaching: mystery investigation: "have you ever noticed this?" (0:00), rules out suspects (default -5.2 dB knob 0:40, velocity 1:00), finds clue (hard pan reaches 0 dBFS 1:20), answer from the manual (1:40), then the why: two speakers vs one (2:01), circular vs triangular law shown as a curve "please tell me you can see why it's called circular" (2:21), A/B (3:02). Defines dBFS in one sentence (0:00). Forum screenshots on screen (OCR 4:09). Advice: "don't fret" (OCR 2:47).
- Hook: relatable observation the viewer has seen; 166 wpm.

### #058 NL78K_CA1HM — how I saved hundreds of hours in Ableton — codacap (3:49, 183k, 2.1k subs)
- Topic: Ableton shortcuts, levelled basic -> master.
- Teaching: rapid list, each shortcut as caption; 203 wpm, 9.4 cuts/min, 49 visual changes/min, text on 94%. Hook: pain + payoff tease "at the end I show you how to make it 304% easier to learn them" (0:00) = open loop to hold to the end (cheat sheet). Mid-video CTA joke "left click, like and subscribe" (1:00). Tiny channel, viral: dense utility + open loop.

### #060 QZQK7JYCy5w — Max Cooper "Resynthesis" keys (DRC) — Imaginando (5:33, 10k)
- Topic: patch recipe in vendor synth. Values dictated ("drop the CUTOFF to 0.284 ... sorry, the cutoff is 0.170" 1:09-1:53), listen only at the end (4:12). Counterexample: settings dictation, no ear-training.

### #062 mvZe9R1UOt0 — Free iZotope Visual Mixer — RecordingStudio9 (15:42, 20k)
- Topic: install/authorise Neutron Visual Mixer + Relay, then drag-to-mix demo.
- Hook: pain question "are you struggling to mix ... don't know where to start?" + "maybe you are a visual mixer" (0:00-0:21) + agenda. 7 minutes of install steps before the concept; low retention format.

### #065 1xPO2Q2QHXk — The Philosophy of Bass — FabFilter / Dan Worrall (32:49, 634k, 2022)
- Topic: why bass doesn't translate: sealed vs ported speakers, subs, rooms, headphones; body bass vs brain bass; ducking; hybrid kick/bass; missing fundamental; parallel distortion; high-pass strategy; analysers vs pink-noise slope; club systems; note ends.
- Teaching: viewer's problem in their own words ("it sounds perfect from your mixing chair... play it in the car ... booms wildly" 0:00-0:44), framed "bad news, but good news at the end" (0:44). Mechanisms as simple models with disclaimers ("speaker designers are probably shouting at the screen ... accurate enough for our purposes" 1:49). Debunks advice with on-screen "Bad Internet Advice #432" cards (OCR 4:20). Coined split: "body bass" vs "brain bass" (8:38) = memorable taxonomy. Missing-fundamental demo with sines, "if you feel a little suspicious..." (18:07-20:15) + payoff "why you can hear the bass on tinny speakers" (20:36). Loops back to opening point (25:52).
- Pacing: 168 wpm scripted; chaptered 18 sections.

### #066 WQ0j-5L5HRI — I deleted FabFilter... — White Sea Studio (10:31, 167k)
- Topic: first-look review of Sonible smart:comp 2 (spectral compression).
- Teaching: unboxing-style discovery ("I didn't read a manual ... just installed and started the camera" 1:26), reactions as content ("Holy cannoli" 2:50). Clickbait title resolves in last minute (9:21 "FabFilter Pro-C, see you later"). Disclosure stated up front (1:06). Reaction format, little teaching.

### #067 q8KumhsjLiI — 10 Winning Sound Design Techniques in 2023 — Alex Rome (9:32, 188k)
- Topic: snare layering, vocal-to-lead, vocoder, cross-decaying chords, vocal phrasing, echo layers, reverse reverb, LFO movement, granular, distortion.
- Teaching: first technique starts at 0:11; "here's a snare everybody has, nothing unique" -> add 2 odd sounds -> hear it (0:00-0:42). Each trick 45-60 s with before/after audio. Self-deprecating demo ("turn your terrible singing into a lead" 0:42). 12.5 cuts/min, jump cuts; "static alert" caption (OCR 7:01).
- Hook: authority list "techniques the biggest artists are using" + payoff (uniqueness, energy) in 10 s.

### #068 t_P3KlUgylE — My FL Studio Template — In The Mix (9:31, 209k) — announcements (giveaway winners) first 1:23, then download/install steps, then tour. Utility video; weak hook for a cold viewer.

### #069 U0Iw8gmXCmk — 7 AI apps that will make you a better musician — Ave Mcree (11:26, 54k) — product showcase (Scaler 2, Melody Sauce, Emergent Drums, pure:limit, Ozone, LANDR, Playbeat). Starts on product with no hook (0:00). Before/after bypass listening (6:23, 8:24).

### #070 Idi61zBfKbM — The Last FL Studio AUDIO SETTINGS Video You'll Need — Scale Audio (23:19, 20k)
- Topic: every FL audio setting: ASIO, buffer, sample rate, triple buffer, priority, safe overloads, playback tracking, multithreading, smart disable, resampling.
- Teaching: exhaustive tour in UI order with symptom-tagged chapters ("Buffer Length (Effects CPU/Latency Issues)") = chapters as search answers. Analogies: ASIO drivers "the kings of routing audio" (0:40), priority "like how tweaked out your computer is" (9:08), 16 vs 32 bit "let's say I've got a ruler" (8:07). Error: Nyquist tied to "Drake's underwater sounds" (3:03) — inaccurate aside. "Good news after the bad news" (17:13).

### #071 0X9wH9A6yxE — Best amp sims for metal (2023) — Xander Raymond Charles (11:18, 18k) — countdown ranking 10 -> 1, 232 wpm opinions, criteria stated (0:40-1:00). Little audio played; ranking format without listening is weak for teaching.

### #072 qImT8OUjOV8 — Every Garbage Mixer Is An Awesome Synthesizer — Simon The Magpie (18:43, 392k, 2023)
- Topic: no-input mixer feedback synthesis (aux send -> input loops, EQ shaping, layering loops, performance), plus ethics of reuse.
- Teaching: reaction/learn-along format: host watches a friend's tutorial for the first time and comments ("I've actually never done it" 0:20). Safety first: "be very careful with the volumes" (1:41-2:01). Step-by-step patching then lots of listening (7:23-13:05). Ending on why (live performance, reuse ethics 14:38-16:28).
- Hook: a found-in-trash object + absurd premise (title), 11.4 cuts/min with comedy cutaways.

### #073 3pgq4cRP5B0 — Top FREE UNIQUE Plug-ins for 2023 — Oversampled (16:08, 883k, 2023)
- Topic: 12 free plugins (Ruina, Pocket Dimension, CRMBL, Prisma, Red Bass, GOYO voice separator, Neutone, Place It, Minimeters, APU loudness, DeeDoubler, Flux Mini).
- Teaching: credibility claim "I tested more than 100 plugins" + selection criteria (0:00-0:20). Each item: "turn a sound like this into this" (0:40) — before/after in the first sentence. Comedy skits as demos (GOYO noise separation: "ladies and gentlemen I'm about to fall from a big hill" 5:58). 13.5 cuts/min, 20 cuts in first 60 s (fastest edit in set).
- Hook: credibility + exclusivity ("not the same plugins as everybody else" 0:20) + "shouldn't be free" title. 63k likes.

### #074 plNqRFCOvgo — The Ultimate Tool for Louder Mixes — Hardcore Music Studio (12:38, 123k, sponsored by Black Salt)
- Topic: clipping vs limiting for loudness; clip drum bus/snare peaks; lower peak, louder perceived.
- Teaching: competitive stakes ("can't have your master coming on after another pro record sounding weak" 0:00), personal struggle + mentor revelation (0:20, 2:48). Shows the old way failing first with volume-matched A/B ("listen to how much worse the mix sounds, specifically the drums" 1:35-1:57) = honest comparison. Mechanism in one line: peaks too short to hear clipped (3:28). Counter-intuitive takeaway "lower ceiling ... actually sounds louder" (7:37-8:19). Admits "you are destroying your transients actually, on purpose" (10:14).

### #075 4acXs-kNbVI — Can't Finish Music? You Need To Do THIS! — Brian Funk (17:47, 89k) — no subs; Whisper of the opening (German auto-dub, wording translated): podcast-style problem hook "never a better time to make music... so why is it so hard to finish?" (0:00-0:18), scope in one sentence (0:24), then personal story of a 4-track cassette recorder as the argument for limits (0:39-1:22). Chapters: choice overload, undo/perfection trap, ideas vs execution, limitations, defining your sound. Mindset topic; talking head (1.1 cuts/min).

### #076 onPuCwLLcZs — Gain Staging is a lie. Here is why. — Mix Elite (7:49, 79k)
- Topic: 32-bit float headroom makes in-the-box clipping/noise mostly irrelevant; gain staging matters for nonlinear plugins (compressor thresholds, saturation, analog emulations) and convenience.
- Teaching: contrarian title vs 046's FAQ. Demo proof: render at -72 dB and +6 dB, normalise, no damage (3:41-5:22). Kinetic captions on every phrase (text 87%, 8.6 cuts/min), IEEE-754 diagram (OCR 0:57). Errors/glibness: "first computer ... 2nd century BC" joke (0:40), "every 3 dB is double the volume" (1:21, ambiguous: power not loudness). Example of a hot take that over-simplifies.

### #077 rf85MrKfdaE — GENIUS Pro Saturation Mix Tricks You Should STEAL — Plugin Alley (5:33, 54k)
- Topic: borrowed pro tricks (Eric Valentine saturation-as-EQ, Scheps Fairchild threshold off, Pretolesi, Bob Bradshaw bass).
- Teaching: name-drop authority per trick, open loop "one trick that can make one of the most difficult instruments get heard" (0:00-0:20) paid off at end. Jokes/analogies ("Wingardium Leviosa" 1:00, "giving the bass a spa day" 5:02). 217 wpm; claims unverified ("military-spec component doubling" 1:40). Few listening moments.

### #078 xZryuoelX8U — multiband will ruin your loud master (unless u do this) — jshstuff (5:51, 196k, 9k subs)
- Topic: minimum-phase multiband crossovers rotate phase and un-square a clipped waveform, so the limiter works harder; linear-phase mode fixes it.
- Teaching: starts with "I've done everything right" checklist (0:00-0:20), shows numbers going wrong (limiter now -8 dB 1:21 "what happened?"), oscilloscope reveals the cause (1:41), fix in one toggle "Boom fixed ... I could end the video" (2:42), then explains phase rotation with a square wave (3:09-4:07). Lowercase deadpan captions ("well, not that loud.." OCR 0:03). Previous title "why u can't get a loud mix (in 5 mins)": title A/B.
- Notable: mystery -> visual evidence -> one-click fix -> why. Tiny channel, viral.

### #079 5UT42-ur080 — Mixing Loud with CTZ Ep.1 — Baphometrix (18:29, 82k)
- Topic: series overview of Clip-to-Zero gain staging: structured busing, clipper cascade, pyramid mixing, VCA trick, crest factor, mastering limiter.
- Teaching: roadmap episode with no demos (0.2 cuts/min, single slide 0.9 visual changes/min). Coined framework names (CTZ, pyramid) + written guide. Social proof (ill.Gates 3:05). Long preamble (0:00-2:02). Shows that a named system builds a following even with plain video.

### #080 lI1LCfTx2lI — Turn Your Voice Into Any Instrument with AI — Ummet Ozcan (12:53, 844k, 2023)
- Topic: train an instrument timbre model (Musicfy) from samples, then convert sung/beatboxed lines.
- Teaching: payoff first: plays the viral result (0:00-0:33), "last week I posted this ... a lot of questions" (0:33). Clears misconceptions before the how ("it might look real-time ... it's not"; "it is not Dubler 2" 0:55-1:18). Steps: dataset export (3:18), training time (4:49), conversion with listening, examples montage (8:45-11:05, on-screen labels AI GUITAR / AI DUDUK). Ends with a values reflection: instruments have soul (11:20).

### #081 wTugkLmMSCM — 5 Habits I Had To UNLEARN — You Suck at Producing (9:00, 228k, 2024)
- Topic: clipping is fine (for loud genres), over-processing drums (pick a better sample), loopitis (4 drum clips at energy levels, locators as a map), reference tracks at matched LUFS, don't mix for every system.
- Teaching: cold open is a parody of the bad habit (stacking plugins on a kick 0:00-0:20) = show the mistake comedically. Clipping explained with sine -> digital clip -> square on oscilloscope and spectrum (1:00-1:41) then real benefit: peak reduction on a drum loop (2:02). "Bad Habit #N" title cards (OCR 0:38, 5:01, 7:47); "same LUFS = same" caption (OCR 5:33). Self-deprecating humour, swearing, 9.3 cuts/min. Ending joke: "it's probably the car" (8:30).

### #082 vlvAaFe1zDk — The Worst Genre of Music is kinda misunderstood — Servida (10:15, 290k, 2024)
- Topic: extratone (1000+ BPM kicks become a tone): describe, listen, attempt, interview an expert, attempt again.
- Teaching: challenge/journey format: audience poll premise (0:00), describe-before-listen (0:20 "more fun if I described it to you before you listen" — prediction), reaction (1:00), first fail, expert email interview (2:45), better attempt with tips (4:44), lesson "step outside your comfort zone" (10:01). The physics nugget: "if you play the kicks fast enough it will create a tone" (2:01).
- Visuals: 15.2 cuts/min, all-caps subtitles on 77% of frames, comment screenshots.

### #083 SeetYsUX9YQ — Introduction to HISE — David Healey (40:40, 22k) — software tour in UI order. Good analogy: "a bit like using a word processor to write a book, you don't need a word processor to read it" (2:01) for dev tool vs end-user. Otherwise unscripted, 0.5 cuts/min.

### #084 2cR4omOL6p4 — I HATED Mixing Until I Learned This Hack — TheCosmicAcademy (6:32, 551k, 2024)
- Topic: EQ decision framework: (1) what's the focus of this section and what competes, (2) static or dynamic overlap -> static EQ vs sidechained dynamic EQ (soothe/Masker), (3) mono or stereo overlap -> mid/side dynamic EQ.
- Teaching: explicitly process not settings: "I'm not here to show you ... my EQ settings, that won't help you; I want to give you the step-by-step framework" (0:20-0:40). Balance taxonomy first (volume, stereo, dynamics, EQ; EQ last 0:40-1:00). Names the common wrong tutorial advice: "solving a dynamic problem with a static solution" (2:42). Analogy "ice cream scoop of an EQ" (6:04). Framework caption "HOW TO KNOW WHICH EQ TO USE: regular / mid-side / dynamic" (OCR 0:31).
- Hook: authority (8,800 producers) + skit with "Moose" putting 5 min on the clock (0:00-0:20). 194 wpm, 13.5 cuts/min, 24 cuts in first 60 s.

### #085 xMx3x7CIdhY — I made a real V8 engine in FL Studio — Misamoto Games (14:55, 43k, 918 subs) — follow-up to a viral demo; engine = kick as piston at BPM-as-RPM, chorus, noise for wind, control surface "gas pedal" with formulas on screen (OCR 11:18 "Piston fire sound's control formula"). Analogy-driven sound design (piston shot = kick). Rough delivery.

### #086 1Db9rGbth_o — Synthesize SNARES that sound REAL using FEEDBACK — Zion Jaymes (17:33, 126k, 12.6k subs, 2024)
- Topic: physical-ish snare: transient excites a feedback delay loop (drum head), EQ in loop = resonance, delay time = pitch, noise for wires, room sends.
- Teaching: positions against existing tutorials: "they go over the same methods since the 90s ... 808/909" (0:40) then plays the target sound (1:00). Vivid sound descriptors: "smacking a 5 gallon water jug on a bunch of sand" vs "breaking a 2x4 over a metal trash can" (1:20). Decomposes the real thing first: stick contact, head vibrating, wires, room (2:45) — model the physics, then build each part. Safety "never let the output exceed the input" (6:27). Fast recap at end (16:06).

### #087 0yTjn0Mjew4 — The Sidechain Method That's Better Than LFO Tool — Mix Elite (7:57, 74k) — result in first 25 s ("5 seconds") then build-from-scratch in Patcher; kinetic captions on 83% of frames; preset-pack plug mid-video (3:56).

### #088 JVQWPSRvwXI — 4 New Tricks for Cleaner Vocals — Sage Audio (8:11, 38k, 2024)
- Topic: detuned-sidechain soothe2 trick, cleanest compression settings (Pro-C2 mastering, soft knee, lookahead), mouth-click removal, parallel compressed mids.
- Teaching: "listen to the before and after so you can decide if they're worth trying" (0:00) = viewer as judge. Each trick: steps -> mechanism -> before/after with same vocal phrase. Combined chain at end (7:05). Laptop/phone listening caveat (6:04).

### #089 SaH_etxNeos — A Trick for writing Orchestral Music like the Pros — Alex Moukala (8:22, 254k, 2022)
- Topic: layering instruments/articulations/libraries in orchestral brass.
- Teaching: single governing metaphor "music is like an onion" (0:00) bookended at 5:46 ("you're going to cry for every layer"). Plays the finished passage first (0:20), then rebuilds it from the "beginner" version (1:00 single horn patch -> 1:20 add bones an octave down -> trumpets -> match percussion rhythm 1:41 -> second library 3:22). Each layer is heard immediately. Mild objection framing ("fine but could be better").
- Hook: metaphor + "check out this track" result demo inside 20 s.
- Pacing: 186 wpm, 7.1 cuts/min; ends with a 1:40 course ad (6:43) = ~20% of runtime.
- Visuals: DAW piano roll, little on-screen text (13%), ad slides at end.

### #090 13OVBtTRDsw — FabFilter Pro-Q: dynamic EQ, sidechain, M/S, A/B — Óscar Calmaestra (11:36, 216k, 2021, ES)
- Topic: 20 features/tricks of Pro-Q 3.
- Teaching: comment-driven hook (0:00 screenshots of viewer requests "la comunidad ya ha hablado"), then a feature list with chapter cards. Each item = scenario ("seguro que os ha pasado esto...", 0:20) -> click path -> benefit. Little audio listening; mainly UI.
- Hook: social proof + promise list ("hoy vais a flipar").
- Pacing: 204 wpm (fast), 2.6 cuts/min, long screen-recording shots; chapter title cards in caps (COMPARACIÓN A/B, AUMENTAR AGUDOS).
- Visuals: text on 61% of frames, mostly section titles and the UI.

### #091 E27eZ323PqA — Maximize Headroom With RMSC (Free) — Beats Basteln (5:01, 6k, 2023)
- Topic: ring-mod sidechain plugin for kick/bass headroom.
- Teaching: shows the result visually first (waveform "ends perfectly at 0 dB", 0:00), then off vs on (0:35) to hear distortion/peaks. Explains mechanism briefly, then honest review: "the only thing I don't understand is why you can set release" (2:02), feature requests (attack/lookahead 2:58). Credits the source video (Borrasca 111).
- Hook: visual proof + "check this out".
- Pacing: 181 wpm, 8.4 cuts/min, 5 min.
- Visuals: meter values zoomed (-23.8 dB, -13.7 dB), plugin UI.

### #092 Mt5NSFYWcOA — How to Link Your MIDI Keyboard Knobs & Faders in FL Studio — XDizzle (4:28, 39k, 2020)
- Topic: FL Studio multilink controllers.
- Teaching: pure procedure, starts on step 1 at 0:00 ("make sure your controller is plugged in"), no concept. One worked example (cutoff/res/attack/decay on GMS). Works because the query is exact.
- Hook: none; the title is the hook (search-intent video).
- Pacing: 181 wpm, single screen capture, ends "I'm out. Peace."
- Visuals: no vis data (blocked); screen recording.

### #093 JE3QM_9sljI — Fundamentals of Rhythm for Electronic Music — Red Means Recording (21:02, 1.0M, 2024)
- Topic: time signatures, swing, beats/measures, syncopation, drum names, polymeter vs polyrhythm, phrasing.
- Teaching: big-picture opener ("rhythm is the placement of sounds in time", 0:00) with genre examples (four-on-the-floor, trap hats). States audience ("beginners and intermediates", 1:00) and admits he learned while researching (humility). Definitions as on-screen glossary cards (BEATS / MEASURES / DOWNBEAT 4:58-5:40). Counting aloud ("1 e and a", 6:53). Plays the same beat with low vs high-frequency sounds (9:02) = constant variable. Drum-machine roll call (10:47-11:30) with name cards. Phrasing rule "A B A C A A D" (17:04). Ends on "use your ears" (19:50).
- Hook: universal claim + scope map of what's covered.
- Pacing: 152 wpm, 3.2 cuts/min, 22 [Music] tags = lots of listening.
- Visuals: text on 56%; definition cards in caps, circular sequencer visual, hardware B-roll.

### #094 TeAjOcOyysw — "this is definitively better than sidechain compression" — Zef Parisoto (1:19, 41k, 2024, vertical)
- Topic: ring-mod sidechain vs his plugin FLVTTER.
- Teaching: stitch/response format (quotes a TikTok, 0:00), then lists disadvantages as bullet captions (0:14: "peaks very high / limited control / missing volume compensation"). Labelled diagram "carrier = the signal that gets ducked" (0:26). Comparison waveform panel (0:46).
- Hook: reacting to a viral claim.
- Pacing: 186 wpm, captions on 93% of frames, 79 s; a short-form product pitch.

### #095 jo_ayanaKo4 — This Plugin Shouldn't Be Free, But Is — Au5 (13:45, 160k, 2024)
- Topic: Spectral Compressor (free) used as de-esser, linear-phase EQ, chordal filter, spectral morph, clipper, gate.
- Teaching: value pitch "can replace about $600 of plugins" (1:01) with list of uses = promise map. Install caveat placed briefly before the demo (1:21). Explains FFT bins with the analogy "think of each bin as a frequency band" (2:43). Each chapter: setup -> sweep a parameter while music plays -> "listen". Delta-signal trick (7:30) to hear what's removed.
- Hook: paradox title + price-anchor value claim.
- Pacing: 133 wpm (slow, music-heavy, 16 [Music] tags), 2.0 cuts/min, long single takes.
- Visuals: almost no text (4%); the plugin UI is the visual.


### #097 i_UmfUERAtI — How Dave Natale Mixes The Rolling Stones (Short) — Rick Beato (0:56, 585k, 2024)
- Topic: live-sound graphic EQ curve, band by band.
- Teaching: an expert walks the 1/3-octave graphic EQ left to right with a reason per region ("160 sounds horrible", "315 is an octave of that", "this is the stuff that hurts. 2K, 2.5, 3.15K"). Memorable plain-language line: "You can't be hitting grandma with 2.5K" (0:28).
- Hook: question "you like the drum sound?" then straight into method.
- Pacing: 200 wpm, 11.6 cuts/min, every word captioned (97%) in big caps.
- Visuals: caption-per-phrase short; frequencies on screen as he says them.

### #098 L_MSH8_HCek — The Science of Perfect Compression — Sage Audio (12:32, 18k, 2024)
- Topic: dB SPL vs dBFS, what compression really does (dynamic range, not just peaks), LUFS weighting, distortion from fast attack, lookahead.
- Teaching: starts with "it probably seems strange to start with this" (0:12) = anticipates objection to a detour. Real-world anchors in pascals (conversation 0.2 Pa, traffic 0.5, jackhammer 2 Pa, 0:40). Reframe "compression is almost synonymous with peak attenuation... but that's not why we use them" (3:01). Sine-sweep test tone + meters (5:01) to show LUFS weighting; disclaimer card "just for demo purposes, don't do this to a master" (6:58).
- Errors/weak spots: the "6 dB doubles perceived loudness" and "doubles the number of ones/zeros" explanation (1:20-1:40) is wrong (6 dB doubles amplitude; ~10 dB is perceived doubling; bits don't work that way) = example of an unverified hand-wave. Mid-roll ad 7:05 and end ad 11:07.
- Pacing: 166 wpm, 1.7 cuts/min, text on 89% (big caps keyword cards: MEASUREMENTS, PASCALS, THE TRUE PURPOSE OF COMP).

### #096 Ffka-hPzug0 — The Other Square Wave — ella the catgirl (4:16, 261k, 2020)
- Topic: phase vs timbre; Fourier square wave with randomised harmonic phases sounds the same but looks different (and has different crest factor).
- Teaching: curiosity question "what if I randomise the starting angle of each circle? Would it still sound like a square wave?" (0:20). Reveal-twist: the music at the start "wasn't actually square waves" (0:40). Side-by-side listening of real vs phase-scrambled (1:00, 1:21), then the one-line principle "your ear hears frequencies and their loudness... the only thing different is the phase" (1:21). Practical consequence at the end: peak height/headroom, triangle wave "compressed by rotating" (3:16).
- Hook: familiar thing (chiptune square) + "what if" + prank reveal. Description "Square waves are a lie".
- Pacing: 130 wpm, 1.4 cuts/min, 4 min, tight. 261k views on a 3.8k-sub channel = concept + reveal works.
- Visuals: epicycle/rotating-circle animation, waveform scope; a model for Sinwave b_plot beats.

### #099 Zkgfa_6PdNc — Microtonal/Xenharmonic Sequencers in Vital & Phase Plant — TRAELMYX (2:29, 1.3k, 2023)
- Topic: LFO step mode as an EDO pitch sequencer (19-EDO).
- Teaching: silent, caption-only steps over music ("Turn on the Paint tool and switch to Step", 0:09; "Set the range to 12 semitones", 0:30). One-line rationale caption. No voice.
- Pacing: 2.5 min, 0.8 cuts/min; text on 62%.

### #100 DrnGI6ce8fY — I tried making my own VST plugin, so you don't have to — GLUEUE (9:03, 174k, 2024)
- Topic: building a delay/downsampler plugin in HISE (no C++).
- Teaching: journey/diary format. Hook mocks "Top 10 VSTs" content (0:00) and asks "what if I could make my own". 5-step roadmap on screen (0:40). Defines jargon in one line each: "framework = a ready set of tools instead of finding each tool yourself" (1:17), "DSP stands for digital signal processing" (3:21). Pre-empts "before you say it's an ad, it's not" (2:01) and "you might say you could do this with standard plugins" (8:15).
- Hook: relatable frustration + promise of a shortcut ("so you don't have to").
- Pacing: 188 wpm, 4.3 cuts/min, 12 cuts in first 60 s; meme inserts and big caps labels (WHAT IS A FRAMEWORK).

### #101 LnT_9Xo3VDQ — 10 Years of Mixing Advice in 10 Minutes, Part 2 — In The Mix (12:15, 171k, 2024)
- Topic: heavy vocal compression can be more natural; phase ≠ polarity; M/S vs L/R EQ; daylight in studios; reading marketing critically; hearing loss.
- Teaching: lesson-list with "controversial, but hear me out" (0:37). Lived analogy: in a room your voice stays level as you move your head, but a close mic changes 5-15 dB (1:00-1:41) — "ears are very complicated, microphones are relatively very simple". Invites correction ("correct me or question me", 0:20). Hearing-loss segment: "you can't hear what you can't hear" (9:26) + plays HF tone test.
- Hook: callback to a viral video + "you don't need to have watched it".
- Pacing: 200 wpm, 3.2 cuts/min, talking head + B-roll, little text (10%).

### #102 NqiejBC30TA — The Clipper Plugin Scam — AP Mastering (9:27, 38k, 2024)
- Topic: clipping = clamp function; aliasing; oversampling; soft clip vs saturation naming.
- Teaching: provocative thesis first ("probably the most stupid thing you can buy", 0:00) then demystifies with 4 lines of code "a 5-year-old could understand" (0:20) — the whole algorithm on screen. Aliasing demo, then oversampling fix (1:40). History story: 90s producers bouncing through hardware (2:09). Definition-based argument "if it's not a clamp it's saturation" (7:35).
- Anti-patterns: plugin announcement inserted at 0:47 right after the hook; contrarian tone overstated (title "scam").
- Pacing: 180 wpm; no vis data (blocked).

### #103 uZ9WQDojQt8 — Headphones Are Not Stereo (mid side phase trickery) — Dan Worrall (16:10, 404k, 2021)
- Topic: LCR mixes on headphones vs speakers; side-channel HPF phase; mid-channel delay; EQ phase rotation for depth.
- Teaching: answers comment objections shown as screenshots (0:22). Core distinction in one breath: "with stereo playback both ears hear both speakers... binaural pipes each channel directly into the corresponding ear" (1:01). Concedes semantics ("you might have a point, but my point is...", 1:41). Explicit listening UX: "this is the point where I should tell you to plug in headphones" (4:06), "you literally won't be able to hear any of the differences" otherwise (4:27). Predict-then-hear: "how much delay do you think I should try? 1 ms seems like..." (8:09). Honest uncertainty: "for reasons I don't entirely understand" (12:57), "sometimes you might not hear any difference at all" (11:55).
- Pacing: 142 wpm, 0.2 cuts/min (one long screen take), 25 [Music] tags = listening-dominant.
- Visuals: plugin UIs, M/S meter; text 81% is UI.

### #104 ijx4Eh83K-8 — Pitching Kicks With Additional Processing (Hardstyle) — On Point Samples (14:18, 33k, 2022)
- Topic: separate kick tail, pitch, re-distort; rawstyle kicks.
- Teaching: "stupid basics" recap then method; lots of before/after ("compared to... and that's not dope man", 3:21). Recap chapter (10:53).
- Anti-patterns: like/subscribe before content (0:00), rambling filler ("like", "you know"), product template plug (1:20, 8:33), jargon unexplained ("999", "pogo").
- Pacing: 187 wpm, 2.4 cuts/min.

### #106 ndG-6-vONNc — Synthesize Kick drums that sound REAL using the power of FM — Zion Jaymes (27:20, 116k, 2025)
- Topic: kick acoustics (near-field vs far-field), FM-noise synthesis of the beater/shell, layering, experimental kicks.
- Teaching: cold open with the result and "it really is that simple" (0:00). Names the status quo and why it's boring: everyone teaches the falling sine 808/909 (0:20-1:42). Physical model first: "kicks sound thumpy only because we shove a microphone inside it" (4:24); imagine the drum-head movement as the waveform (7:06). Admits uncertainty humorously ("I'm only pretending that I know", 14:15). Analogy: noise excitation "like flicking a piece of paper on a larger scale" (16:24). ProTip card (19:03).
- Hook: result-first + "all the other tutorials are the same".
- Pacing: 172 wpm, 8 cuts/min, 22 [Music] tags; meme cutaways, Wikipedia gag (12:37).

### #107 J6RIkBoQPMQ — Mastering Without Limiters — Sage Audio (13:54, 31k, 2025)
- Topic: maximisers, inflators, saturation as loudness instead of brickwall limiting.
- Teaching: follow-up to a contested video (0:00); scope promise includes "when this method works well and when it may be more trouble than it's worth" (0:20) = honest limits. Loudness-matched A/B at -8 LUFS first (0:40). Plugins enabled one at a time with LUFS readout (4:43). Genre test (8:47, hip-hop failure case 10:24).
- Anti-patterns: mid-roll service ad (8:06-8:47).
- Pacing: 175 wpm, 7.2 cuts/min, text 84% (plugin names, LUFS).

### #108 MQdwn8fJHqI — What is a decibel, anyway? — Ghost Note Audio (16:26, 3.7k, 2025)
- Topic: peak/RMS, log scales, Bel/deci, power vs voltage dB, dB SPL, dBu/dBV, bits, dBFS, LUFS.
- Teaching: agenda list on screen (0:14). Optional-depth pop-ups: "feel free to stop and read, not necessary to follow along" (0:20) — tangents layered as on-screen footnotes. Concrete analogies: light bulb on AC vs DC for RMS (1:41-2:01); "10 mosquitoes might be perceived as twice as loud as one" (4:03). Formula cards with plain rule "10 dB for 10x power, 20 dB for 10x voltage" (6:03). Disclaimers "this is quite a simplification... I'm not a physicist" (7:13).
- Pacing: 166 wpm, 1.5 cuts/min, slide-based, 16 min for a 3.7k-view result = thorough but low reach; no hook beyond agenda.
- Visuals: formula slides, level-reference tables.

### #105 XAr08Gj0u3g — ranking all 354 free VSTs i've ever used — scibot9000 (6:44:48)
- Long-form ranking marathon; outside scripting scope (analysed only by metadata). Noted as a format: ranking with audio per item.

### #109 -pb7ZSwaNic — Tearout Cello Bass In Serum 2?! — Hard Academy (2:09)
- Topic: preset recipe from a cello sample.
- Teaching: pure settings dictation at 189 wpm ("change the drive to 63%... the pre-delay to 22 ms", 0:20-2:00), almost no reason given for any value; ends "that's disgusting". The clearest example of settings-dictation anti-pattern (cf. 004, 060).
- Pacing: 0.9 cuts/min, one screen take; captions for UI steps.

### #110 MIxUNRAt_e4 — heavy distortion without losing dynamics — jshstuff (6:35, 133k, 2023)
- Topic: companding (compress -> saturate -> expand).
- Teaching: sets up the problem first: "how can I get the dynamics back after saturating?" (0:20). Borrowed one-liner from Au5: clippers "convert peak energy into harmonic energy" (0:20). Problem demo on drums (0:44) -> mechanism -> A/B "as thick as the clipper but dynamics preserved" (1:41) -> builds it from scratch in Bitwig Grid (3:45) -> two more sources (vocal, saw pluck) -> summary. Honest "I think I actually messed up the math" (4:44).
- Pacing: 179 wpm, chapters for each example.

### #111 OzLEwdcDXWo — Ring Mod Sidechaining Tutorial — Borrasca (10:17, 16k, 2021)
- Topic: rectified drums as a ring-mod gain curve to duck sub.
- Teaching: states the measurable goal "not crossing 0 dB, not hitting the limiter" (0:40); shows >5 dB of overs without it (1:01); oscilloscope as proof. Mental model "think of this as the volume curve" (4:46), "a negative volume shape" (6:47). Compares to normal sidechain compression (7:54).
- Weak spots: 94 wpm, hesitant delivery, "third time uploading" preamble; source of 091/094 trend.

### #112 9CLoAekkxjs — The FORBIDDEN Mode — Ben Levin (6:01, 13k, 2025)
- Topic: Locrian bb7 (7th mode of harmonic major).
- Teaching: hears every note over a drone first, with the rule "as long as C feels like home, you're in the mode" (0:20) = ear-first definition. Builds triads on each degree (1:45) shown as chord labels. Then a complete song in the mode (3:38) = payoff as performance. Comic frame (character needs a song "to purify this state").
- Pacing: 80 wpm (music-heavy, 13 [Music] tags), 9.8 cuts/min, text on 67% (note names, formulas).

### #113 -9rTxQr1194 — How to DOOM Like Mick Gordon — CyberBlitz (29:19, 12k, 2025)
- Topic: overcompression, waveshaping, oscillators, creative FX, parallel chains; 18-min patch breakdowns.
- Teaching: "primary principles" list (0:13) then each with plugin demo; waveshaping explained "think of this like a graph" (4:19); upward-compression trick that pulls up the absent synth (1:26). Second half = patch walkthroughs with little why.
- Pacing: 178 wpm, 6.1 cuts/min (18 in first 60 s), "watch your ears" warning (1:06).

### #114 0fUC_x2BaWk — Baby Audio ATOMS review — sonicstate (22:38, 56k, 2024)
- Topic: mass-spring physical modelling synth.
- Teaching: 30 s of sound before speech (0:00), then concept "masses connected by springs... you bow it" (0:49). Review-play format, improvised; admits "I'm not going to pretend to give you a full explanation" (10:10).
- Pacing: 105 wpm, 47 [Music] tags = mostly playing; good listening, weak explanation.

### #115 H-P8BYPU574 — How To Sound Design Frogs — Amfivolía (59:34, 26k, 2025)
- Topic: bioacoustics (frequency-body size, acoustic niche hypothesis), harmonic analysis, wavetable synthesis of 6 species, chorus system.
- Teaching: result first: "the following sounds have been synthesized entirely from scratch" (0:00) with 45 s of soundscape. Science section with cited sources on slides (3:29 Pijanowski, 3:50 "inverse relationship between body size and frequency"). Analysis method in plugdata to measure pulse rate (10:16-11:15), subharmonics explained (13:17). Then reference-matching synthesis per species. Parameters tied to biology (temperature macro raises pulse rate, 30:10; aggression knob, 20:04). "Be as analytical as you are creative" (14:18).
- Pacing: 143 wpm, 0.2 cuts/min, 60 min; very deep, slide + screen. A model for science-backed sound design.

### #116 azgnkpghwz0 — Scream Patch Tutorial — Peter Speer (3:54, 3.3k, 2021)
- Topic: modular scream via audio-rate FM + feedback. No speech; patch-point captions (DPO VCO square out -> VCA), audio from 1:00. Caption-only modular demo.

### #117 FTdXOWKIQc4 — Tune Your Bass Drum Quick & Easy — Rob Brown (14:58, 485k, 2018)
- Topic: kick head tuning.
- Teaching: "workshop" framing: "the intention is for us to tune together... get your drum key" (0:20-1:01) = viewer does it alongside. Reduces to "only two things you need to know": tighter front head = more tone, looser = more punch (1:01-1:21). Mnemonic rhyme "tune it flat and turn it back" (3:43). Anti-precision: "I'm not counting turns, it doesn't make any difference" (5:09). THE RESULT chapter with mallet test (10:17).
- Pacing: 127 wpm, relaxed, physical demo.

### #118 -gHvQTGi5bk — Make Chords That Vibe Using The Wormhole Method — Jaron Lopez (18:13, 622k, 2025)
- Topic: alternating two unrelated min11 chords (Cm11 <-> Abm11), voice leading, then drums and bass.
- Teaching: emotional hook "sometimes normal chord progressions depress me" (0:00) + names the 1-4-5-6 problem. Coined name "wormhole method" (0:46) with metaphor "teleport through a wormhole... throwing a wrench into the spokes of this harmonic wheel". Build rule "start with the root and skip a note until you reach 11" (1:46). Story metaphor "like two characters from completely different backgrounds" (6:57). Common-tone voice leading heard (4:53 "let's hear it again"). Velocity values named; hi-hat ghost notes "the chatter, the syllables you feel more than you hear" (10:10).
- Pacing: 136 wpm, 46 [Music] tags, 4.4 cuts/min; chord names on screen (CMIN11, AbMIN11).

### #119 -rNBs6H1BMA — How Limp Bizkit used an audio illusion — Mixed Signals (5:06, 880k, 2025)
- Topic: tritone paradox (Shepard tones a tritone apart), regional perception (Deutsch), the "Break Stuff" riff.
- Teaching: pop-culture hook + "I was shocked to realize" (0:20). Minimum prerequisites only: "all you need to know is..." Shepard tone + tritone defined in one sentence each (0:40-1:20). Listening test with a task: "your job is to tell me whether the second note is higher or lower... leave a comment" (1:20) = prediction + participation. Then the song riff and re-listen "once you hear it..." (4:24).
- Pacing: 173 wpm, 5 min; huge reach (880k). Model for a Sinwave short: illusion + famous song + viewer test.

### #121 netcpYINyBQ — Synthesize Cymbals and Hi-Hats that sound REAL (parallel comb filters) — Zion Jaymes (65:02, 57k, 2025)
- Topic: cymbal physics (excitation, dispersion, resonance, modes) -> impulse + bus feedback + comb-filter resonators.
- Teaching: 50 s of results first, then the quest story ("9 months ago... I didn't even know if it was possible", 0:51). Critiques the status quo by playing bad tutorial results (1:11-1:51: "that's not how you make a hi-hat. There's no methodology"). Credits prior art "the Au5 method" with a pros/cons card (3:50). Science section breaks the sound into 3 stages (Excitation / Dispersion / Resonance, 8:23-13:16). Reasoning by elimination: "a reverb plugin isn't going to create any new frequencies... can you think of an effect that gets brighter as it gets louder? That's right, distortion" (9:10) = Socratic question. Demystifying chain: "a comb filter is just a really short delay in parallel with the dry signal" (30:09), "a reverb is basically a complex matrix of delays" (14:56). Admits limits "this model is not perfect" (17:00).
- Pacing: 165 wpm, 9 cuts/min, 60 [Music] tags; meme captions ("I don't understand any of this", 8:08). Chapters: story / science / synthesis / sound design / coda.

### #122 Se3fRvjle8M — 3 Irresistible Vocal Tricks The Pros Use To Hook You — Cableguys (10:22, 41k, 2025)
- Topic: dolphin vocal lead (pitch, formant, distortion), trance gate, formant shifting.
- Teaching: name-drop hook (Skrillex, Bicep, Fred again, 0:00); each trick anchored to a famous record ("Where Are You Now", 0:30) then rebuilt on a phrase; "you want to do the opposite and destroy intelligibility" (1:40) = counter-intuitive rule. Second example "same voice over different drums" (3:01) = transfer. Numbered title cards (VOCAL TRICK #2).
- Pacing: 152 wpm, 7.7 cuts/min, 17 [Music]; vendor tutorial with plugin plug at 0:20 and end.

### #123 oofC3jkmaU8 — The curve that forever changed my mixdowns — Virtual Riot (7:46, 113k, 2025)
- Topic: equal-loudness (Fletcher-Munson) contours and how they shape EQ, harshness control and multiband mastering.
- Teaching: hook = the graph itself on screen + "this is the curve that forever changed how I think" (0:00). Explains how to read the graph ("the further down, the more sensitive", 0:20). White noise sounds bright -> pink/brown noise are "just white noise with a tilt EQ" (1:00) = listening proof. Evolutionary story (snapping twig, baby's scream, 1:20) flagged with an on-screen "SPECULATION / THIS IS NOT MEDICAL ADVICE" card (4:41). Applies to supersaw before/after (3:21), then mastering chain, then build-your-own.
- Pacing: 217 wpm (fast), 3.2 cuts/min. Good model: one graph -> one principle -> 3 applications.

### #124 tzhQDqQ2NWw — 5 Ultimate Sound Design Techniques Using Sine Waves — AHEE (16:07, 28k, 2023)
- Topic: additive, distortion/filter, FM, resonance/comb, unison stacking.
- Teaching: plays all results first (0:20), then each technique by name with definition ("this process is called additive synthesis because you're adding up sine waves", 1:23). FM history aside (7:20). Mostly "play around with it".
- Pacing: 141 wpm; pack plug at 0:20 and 14:15.

### #125 _SyB2WqKwP4 — I Invented an Audio Filter | The Ultracomb — Au5 (8:32, 102k, 2024)
- Topic: comb filtering from delay (harmonic notches) vs phase shift (inharmonic) vs frequency shift ("Shepard filter"); combined into a new filter.
- Teaching: result first (0:00 music), then "drop the science" with a one-sentence definition: "comb filtering occurs when a signal interferes with a time-shifted or phase-shifted version of itself" (0:41). Pink noise + spectrum analyser to SEE notches (1:01). Builds each module from free plugins, combines, then bass jam and demo song.
- Pacing: 127 wpm, chapters; vis blocked.

### #126 kfVqiogCJbA — My simplified approach to complex waveguide synthesis — 9b0 (7:59, 3.5k, 2025)
- Topic: Karplus-Strong, bidirectional waveguides, scattering junctions, nested allpass trick.
- Teaching: definition chain that collapses jargon: "Karplus-Strong is just a fancy name for a comb filter, which is another fancy name for a delay with feedback" (0:21). Each parameter mapped to a perceptual result: feedback = release time, length = pitch, exciter = timbre (0:42). Physical story of a wave on a string, reflection inverts polarity (1:04-1:26). Cites the academic paper (7:37). Optional depth flagged: "you don't need to go that deep to use them" (4:07).
- Pacing: 145 wpm, slide-style animated captions (text 64%).

### #127 x6x2vAfTyck — Thunderbolt siren synth in under 60 s — UtahSirens (0:54, 20k)
- Topic: Audacity sweeps (400 Hz, x1.2 minor third, sum = overtone). Time-boxed recipe short; numbers stated as arithmetic ("multiply 400 by 1.2 and you get its minor third"). Captions 96%.

### #128 zYgAPuCrydg — Veritasium's Audio Illusion But It Actually Fools You This Time — WetBadger (1:59, 156k, 2024)
- Topic: missing fundamental / virtual pitch vs brightness.
- Teaching: response to a famous video, shows comment screenshots of why it failed (0:05). Listening test "which one do you think is higher?" (0:40) then reveal with numbers: A = 100-800 Hz, B = 120-840 Hz, B's harmonics imply a 60 Hz fundamental (1:00-1:46).
- Pacing: 2 min, 156k views on a 319-sub channel = a correct, testable illusion beats production value.

### #129 F1RsE4J9k9w — Sound Design Theory: 8 Types of Audio Synthesis — Woochia (18:02, 119k, 2020)
- Topic: additive, subtractive, wavetable, AM/ring, FM, waveshaping, hard sync, granular.
- Teaching: series callback + prerequisite pointer ("if you don't know what the harmonic series is, watch my old episode", 0:40). Each type: definition sentence -> where in Operator/Serum -> listen. Same-tone links: "an oscillator and an LFO are basically the same thing, only the LFO oscillates way slower" (7:51). Numbered caption cards with extra details for readers (1:52, 3:42). Hard-sync rules as numbered captions (12:22, 12:54).
- Pacing: 147 wpm, 0.4 cuts/min, text 71%; a reference "survey" video.

### #130 CKXV--9u5A4 — All Serum's Warp Modes in Phase Plant — Making Music On The Computer (13:52, 6k, 2021)
- Recipe list, starts on step 1 at 0:00, click-by-click wavetable editing with no explanation of why each warp sounds as it does. 105 wpm, one take. Reference/lookup format.

### #131 ePVOYPmI35c — Phase Plant Tutorials 44 - Softening Sync — Aradian (1:15)
- One trick, one mechanism: AM explained in two sentences ("when the modulating wave is at its lowest point that's basically zero volume", 0:20) then "make sure your phases are lined up". Micro-lesson format.

### #132 1oj0Usyy_ds — I tried 100 AI Music Tools… These are the ONLY ones worth using — Music By Mattie (15:12, 518k, 2025)
- Topic: AI samplers, voice changers, stem separation, MIDI generators, AI plugins, song generators.
- Teaching: curation hook "tested over 100... most are completely useless, but a few are insanely good" (0:00) = filtering promise. Category chapters; each tool = what it is -> click demo -> made a beat with it -> verdict. Legality caveat (4:03).
- Pacing: 222 wpm, 19.8 cuts/min (fastest of the set), 28 cuts in first 60 s, jump-cut talking head. Shows that listicle/review content runs fast; concept teaching doesn't need to.

### #133 DeWnyWtX0DE — I have Revolutionized Bass Synthesis for Psytrance?! — Projektor (10:55, 4k, 2022)
- Topic: filter phase shift as a by-product of multiband processing; separating "processing" from "phasing" with a free-form phase plugin.
- Teaching: two-tier structure stated up front: "I'll dumb it down in the first part; if you're familiar, skip to the second part" (0:00) = audience routing. Oscilloscope shows the saw getting "wobbly" once a 1:1 multiband split is inserted with no compression (1:40) = isolates the variable. Too-much warning (4:29).
- Anti-patterns: 206 wpm with 5 self-promo cards (Patreon, presets, masterclass, donate, music) over a 10-min video.

### #134 Kl5QIcQKFUM — MPE for Serum 2: Synthesizing Human Voices — thoughtForm Max (54:31, 1.2k, 2026)
- Topic: glottal wavetable, formant filter tracking, vowel/body-size via formant shift, subharmonics for masculine voices, breath noise.
- Teaching: sung demo first (0:00), then step build with very long listening; physical/ergonomic advice for MPE pressure curves (5:17). Perceptual mapping: formant knob low = "much larger person... a giant" (29:33-31:13); naive assumption corrected: "you might naively think men are bigger so just turn down the formant" -> need subharmonics (34:15-35:02).
- Pacing: 95 wpm, 56 [Music] tags, 54 min.

### #135 Rapv1lcXagA — How to make tearout dubstep like NIMDA — Swampy (17:46, 12k, 2026)
- Topic: drop breakdown (wavetable from a bass loop, FM, resampling, fills, sub).
- Teaching: comedy cold open (fake "1 billion subscribers", 0:20), then "strip this sound to the bone" — mute all processing and add back (1:20, 4:06) = good deconstruction move. Otherwise chain-reading ("I don't know why we're boosting that, but we're doing it", 12:20).
- Pacing: 139 wpm, 12 cuts/min, 33 cuts in first 60 s.

### #136 vUyraSRS8E8 — The Mathematically Perfect Compressor Settings — Music By Mattie (7:34, 11k, 2026)
- Topic: tempo-synced attack/release (60,000 / BPM ms per beat, halve for subdivisions).
- Teaching: names the real pain: "compression is difficult to hear... you paused a video and stole their settings, and it didn't sound good. Timing is relative" (0:20-0:40) = explains why copying settings fails. Reframe "compression isn't just volume, it's about timing; think of a compressor as an envelope" (1:20). Chooses 100 BPM "so the numbers don't get crazy" (2:41) = pick demo values for easy maths. Snare on 2 and 4 -> half note 1200 ms -> before/after (3:21-4:03), level-matched (4:23).
- Caveat: "mathematically perfect" overclaims; ends in a plug for his calculator (6:00).
- Pacing: 192 wpm, formula on screen (60,000 / BPM).

### #137 gvJi6BBlOQY — DOOM-Style Neuro Bass in 2 Minutes — AYJINPLATES (2:22)
- No transcript and visual download blocked; skipped (preset recipe short).

### #138 091Sgar1ny4 — I Found an AWESOME Compression Trick! — White Sea Studio (11:31, 24k, 2026)
- Topic: zero-latency look-ahead by duplicating a track, shifting it earlier and using it as external sidechain; works with analog hardware.
- Teaching: the whole trick in the first 25 s ("just duplicate the track and shift it ahead... you're welcome", 0:00) = answer-first hook. Then the why: compressor as "automated volume controller" with a VU-needle being pulled (0:25-1:27); internal split between audio path and detector path (1:47) = the key mental model. Listening at exaggerated settings "I really want to hear results" (3:48). Then hardware version and creative extensions (sidechain from other stems).
- Pacing: 155 wpm, 23 [Music] tags.

### #139 elJiUz7Gfr0 — Learn to compose Cinematic Music: 1 Hour Free Course — Cinematic Composing (58:24, 33k, 2024)
- Topic: CC dynamics, templates, separation by register/timbre, cinematic clichés per emotion (love, sadness, suspense, action, fantasy), section development, finding clients.
- Teaching: "five secrets" framework + credentials block (0:40-1:20: Netflix, Berklee, 5,000 students). Each secret ends with a recap list. Emotion-to-recipe tables ("love = major chords, diatonic melodies; sadness = similar but minor", 21:14). "The motor" as the named engine of action music (23:01, 27:07). Live-class excerpts.
- Pacing: 141 wpm, 65 [Music] tags; funnel to a paid class.

### #140 TGYRQXOBcLc — Small Crowd Cheering.wav — Posy (13:44, 161k, 2026)
- Topic: why engines sound as they do (cylinders = phase-shifted saws; 4-cyl sounds two octaves above RPM; firing order), game engine sample loops and their pitch errors, electric-car sounds.
- Teaching: curiosity teaser title, then builds an engine from sawtooths: one saw, a second at 180° "sounds an octave higher than the actual RPM", add 90°/270° (0:00-0:42) = synthesis-as-explanation. Then real-world detours (rally game sound library). Wanders on purpose ("this video is all over the place").
- Pacing: 83 wpm (lots of sound), 10.9 cuts/min. Borderline on-topic; strong example of explaining a physical sound by rebuilding it.

### #141 ePW0UoAPu3Y — NIMDA/YVM3 style mixing - brutal distortion but clean — Letsynthesize (8:50, 17k, 2026)
- Topic: perceived loudness/distortion from noise layers, rattles, saturated sub, mid-side reference analysis.
- Teaching: reference-track analysis first with M/S utility "this is what we can hear" (0:56) = listen to the target before building. Key insight "the illusion that it is heavily saturated... the kick isn't actually distorted" (6:19-6:39) with waveform proof.
- Pacing: 174 wpm; "1 million tips" hyperbole.

### #142 EzMfpMZwuRY — How To Get A Punchy, Clean Low End (Step By Step) — Mix Elite (15:40, 42k, 2026)
- Topic: muddiness = loudness + density under 500 Hz; room resonance; kick/bass length; sidechain; low cuts; reverb low end; masking; mono low end; compression.
- Teaching: fake-out hook "just cut it on the master. Thanks for watching" then "yeah, but..." (0:00-0:20) = joke that sets up the real nuance. Density demo: one sine not muddy, four sines muddy (0:20) = minimal listening proof. DIY room-resonance test with a sine sweep (0:40). "The lower the frequency, the longer it lives" (1:41) = memorable physics rule. Release = one quarter note computed from tempo (2:41). Numbered steps in chapter titles.
- Pacing: 171 wpm, 56 [Music] tags (lots of before/after); course funnel.

### #143 XGBKdRrFkzU — Recreating DOOM's Heaviest Bass - FREE Synth Method — Brian Gosling (9:32, 8k, 2025)
- Topic: sine + white noise into hard clip, random LFOs, filter feedback.
- Teaching: result demo first; principle "there's some magic when you feed a sine and white noise into a distortion" with on/off of the noise (1:01-1:22); rule captions ("more resonance = more feedback", 4:13; "order of FX is important", 5:47).
- Pacing: 194 wpm, 21 cuts in first 60 s, step captions.

### #144 YKVUznl6sDc — Recreating Periphery "Mr. God" bass tone — Terence Boyd (7:45, 7k, 2026)
- Chain walkthrough (DI, amp sims, bus) with settings and short solos; little why. 0.6 cuts/min.

### #145 gc467FHPEgE — We Made a FREE Plugin… Scream — Cure (8:08, 103k, 2026)
- Product walkthrough: origin story (Massive's scream filter as a standalone), each of 5 controls defined in one line with all-caps kinetic captions ("CUTOFF IS YOUR LOW-PASS FILTER. SCREAM IS YOUR TONE", 1:00), known issue + fix (ringing, 2:44), audio examples with/without (6:12).

### #146 1R3FzizMVis — Ranking Every COLORSLOP Plugin — LightningPigTV (42:23, 16k, 2026)
- Tier list with criteria stated up front (1:30) and a coined category name "color slop" defined by function: "if you can put in a dry signal, pick a key, and get out color bass, that's color slop" (0:40-1:00). Audio per plugin. Rambling delivery, 42 min.

### #147 m3W6OLnw8sA — Cyberpunk acid guitars in 2 minutes — AYJINPLATES (2:10, 25k, 2026)
- No voice; step captions over audio ("CLASSIC BANDPASS FOR ACID BASSES", "ADD A GUITAR AMP SIM TO TURN THIS INTO A GUITAR", "= ACID BASS GUITAR"). Starts with "SOUND IN CONTEXT" (0:00) = result first. Caption-only recipe short.

### #148 xY81GM_GDd4 — When Linear Phase EQ actually matters — TildeSounds (15:08, 2k, 2026)
- Topic: when linear phase matters: parallel/correlated sources, M/S EQ on panned sounds, clipped sounds, multiband splits.
- Teaching: sets a default assumption first: "make the baseline assumption that linear phase isn't necessary" (0:00) then three exceptions = "default + exceptions" structure. Uses an analyser to show the notch from parallel HPF (1:20) and a sine test tone that "jumps between left and right speaker" under minimum-phase M/S EQ (7:08) — "a sine test is the clearest and easiest to hear" (6:27).
- Pacing: 164 wpm, 0.4 cuts/min, unscripted ("I don't have it installed").

### #150 0wqqGQxwIXI — Metallic & glitchy sounds with stock plugins — Trash Sound Design (4:32, 6k, 2026)
- Chain overview first, each module with its role in one clause ("Transporter... simulates the sound being stretched; multiband delay is responsible for the metallic effect", 0:00-0:20), then build, then "sound presentation" on several sources. Good "map before build" opener.

### #151 YZQdOkoTvow — Almost everyone gets these 10 things completely backward! — AP Mastering (20:24, 29k, 2026)
- Topic: counter-intuitive audio rules: turn drums down to make them fatter, record farther to sound closer, reduce highs for brightness, turn sub down for more sub, less dynamic range to increase it, remove to add, stereo widening makes mixes narrow.
- Teaching: paradox list; opens with a non-audio demo (film lighting: more light for a darker mood, 1:04-2:01) shown live on camera. Participation prompt "tell me how many were obvious to you" (0:40). Each paradox: intuitive belief -> why it fails -> demo. Silence-before-drop raises perceived dynamics (7:45).
- Anti-patterns: announces a side channel and a "triggering" bonus in the intro (0:20-0:40).

### #152 ofNymEp4fo8 — This feels wrong but it's why your music sounds repetitive — Luca Bade (9:25, 29k, 2026)
- Topic: why repetitive tracks don't feel "loopy": loop-length boundaries; roles (foundation / slowly changing elements); progressive vs structured arrangement as a spectrum.
- Teaching: paradox hook "using variation the wrong way might be what makes your track sound like a loop" (0:00) + plays two very repetitive tracks that don't feel loopy (0:00-0:20). Coaching-slide diagrams of 2-bar loops (0:53-1:18) with "everything is repeating over the length of 4 bars". Analogy "like a sports team: if every member does the same thing, it's not a team" (5:55). Explicit hedge "this is a spectrum, not a hard rule" (7:06). Named takeaways #1/#2 (4:26, 7:13).
- Pacing: 170 wpm, text 67% (diagrams), student project as case study.

### #153 k4z5k9eIJ7I — Mick Gordon's BFG Division synth lead — Tonepusher (6:57, 12k, 2024)
- Analysis-before-recipe: "I had to pinpoint the elements that make this sound unique... three elements: portamento, unstable texture, subtle distortion" (0:43-1:03), then builds; "this is the secret sauce: FM from noise" (2:25). Nostalgic hook "do you remember the first time you heard that song?" (0:00). 14.8 cuts/min.

### #154 jQgITl0OYXQ — I produced 1100 songs and learned this — AWAKEND (20:53, 177k, 2026)
- Topic: 26 lessons (write song before producing, sound selection, intentional layering, automation, less reverb, finishing, listening away from studio, health, focus, volume, samples, theory, headphones, feedback, niche, rejection, consistency, comparison).
- Teaching: credentials + "so you don't have to" (0:00-0:20). Each lesson = claim -> reframe ("most producers think they have a design problem; they have an order-of-operations problem", 0:20) -> famous-song evidence (Levels, Language, 0:40). Summary caption card per lesson.
- Pacing: 242 wpm (fastest speech in the set), 10.4 cuts/min, text 87% — listicle density.

### #155 Y7TesKMSE74 — The Math Behind Music and Sound Synthesis — Gonkee (12:06, 693k, 2021)
- Topic: pressure waves, pitch vs frequency (exponential), octave = 2x, semitone = 2^(1/12), consonance as simple ratios, Fourier, harmonic series, timbre, basic waveforms.
- Teaching: first-principles chain from air pressure (0:00) to synth waveforms (7:37); each step a single equation or ratio on screen. Counter-example to clear a misconception: 200->400->600 Hz are not equal pitch steps; equal ratios are (0:44-1:06). Hear-and-see consonance: simple ratios "produce a regular pattern when added" vs dissonant irregular pattern (3:24). Additive build of square/triangle/saw with analyser (8:59-10:08). Applies to genres: square for chiptune (10:57).
- Pacing: 131 wpm, 0.1 cuts/min (single continuous animation), text 89%. Calm scripted VO + motion graphics => 693k views. Closest existing model to Sinwave's format.

### #156 NFo2AXf78xk — Why composers must learn the overtone series — Score Circuit (6:45, 110k, 2023)
- Topic: harmonic series maths (55 Hz x n), microtonal overtones, timbre as overtone spectrum, Ravel's Boléro hybrid orchestration.
- Teaching: challenge hook "don't believe me? Tell me what instruments are playing this melody" (0:00-0:36) then reveal (piccolos, horn, celesta) = guessing game. "Hertz is the number of vibrations, oscillations, beats, pulses, clicks, claps, slaps... per second" (1:37) = playful definition by list. Times-table build 2x55, 3x55 with notes (1:51-2:03). "Our ears summarize these overtones as sound colour" (3:19). Returns to Ravel to close the loop (4:26-6:14).
- Pacing: 156 wpm, 8.3 cuts/min; definition cards and big caps questions ("WHAT DOES THIS HAVE TO DO WITH ORCHESTRATION?", 4:28) as section hinges.

### #157 TGAB-0ZDVZY — Math of Musical Scales, Part 1 — Patrick Reynolds (13:51, 107k, 2020)
- Topic: no "natural" scale; cents; wave physics; harmonics; building a scale from the harmonic series (fold by halving).
- Teaching: opens by playing a harmonic-series scale, "if this sounds strange..." (0:00); thesis "any method of creating a scale necessitates compromise" (0:43) + culture disclaimer (1:05). Handwritten notes on screen with self-correction ("I'm saying 'ratio' when I should say 'factor'", 3:21). Uses an online Fourier applet (7:47). Worked arithmetic of folding harmonics into one octave (9:25-10:34) with "Duplicate!" marks.
- Pacing: 161 wpm, 0.6 cuts/min; low-fi whiteboard. Subtitles here are an auto-translation (odd phrasing).

### #158 XFXwsKKTkfY — BENDY FL Studio piano roll bends — superjoebob (3:48)
- No transcript; caption-only plugin demo. Skipped for teaching analysis.

### #159 jA7gdz56LtY — How to Write a Great Melody (Over Chords) — David Bruce (18:49, 1.7M, 2022)
- Topic: 10 tips: chord tones, inversions/other paths, passing/neighbour notes, suspensions/anticipations/pedal, sequences, overall shape, adapting sequences, steps vs leaps, rhythm, expectation.
- Teaching: one constant example (the Andalusian cadence Am-G-F-E7) through all ten tips (0:00) = the constant-variable method; each tip heard on live violin (Charlotte) right after it's stated. Countdown "from most obvious to more subtle" (1:02) = difficulty ramp. Memorable framings: "you're never more than a step away from a resolution" (5:38); "movement by step is the minimal-effort approach to melody, any leap is..." (13:38); "everything in moderation" card. Final demo melody combining all tips (17:12).
- Pacing: 154 wpm, 5.6 cuts/min, 19 [Music]; caps chapter cards (USE NOTES FROM THE CHORDS, PASSING NOTES & OTHER NON-CHORD TONES).

### #160 l_gV-2jU7zE — How to write interesting chord progressions — Michael Keithson (25:10, 266k, 2026)
- Topic: diatonic chords, secondary dominants, modal interchange, ii-Vs, tritone subs, diminished chords.
- Teaching: personal journey frame "when I was a beginner, all I could do was mooch about diatonic chords" (0:20) then a single visual map "the key centre with strands coming off" (1:41) used as the spine of the video (free PDF). Each strand: rule ("secondary dominants are always a fifth above wherever you're heading", 4:03) -> play it at the piano. Thinks in scale degrees so it transfers to any key (7:19). Diminished chord as "four dominant chords depending on the bass note" (15:34).
- Pacing: 176 wpm, 102 [Music] tags = constant playing; vis blocked.

### #161 hkzxV5xD2OE — FL Studio 20 - Automate VST Parameters in Patcher — Nothin' Much (0:49)
- No transcript; silent screen capture micro-tip. Skipped for teaching analysis.

### #162 wqc8rZnzTVI — FM Synthesis Explained: A Musician's Guide — Venus Theory (23:41, 187k, 2021)
- Topic: FM history (Chowning, Synclavier, DX7), carrier/modulator, first patch, ratios, feedback, linear vs exponential FM, 9 sound-design tips.
- Teaching: absurd-history cold open (1960s oddities, 0:00-0:20) leading to Chowning = comedic narrative hook. Analogy for DX7 programming "like writing a novel on a Nokia 3310" (1:40). Admits the dry first draft was "incredibly boring... four people would watch" so he restructured (4:01) = self-aware pacing. Demystifies: "algorithms is a big scary word but it doesn't really mean much" (7:05); "it's really not that complicated" (7:45). Characters framing "in one corner the carrier, in the other the modulator" (5:44). Tips list with chapters; closing "don't stress about it too much" (22:08).
- Pacing: 159 wpm; vis blocked.

### #163 Z-VjDxckkg8 — Recreating The Impossible Rhythm Illusion In "The Odyssey" Soundtrack — Signals Music Studio (8:44, 1.76M, 2026)
- Topic: Risset rhythm (tempo-Shepard), dropped subdivisions, hemiola, pitch riser.
- Teaching: hook = paradox in one sentence: "it speeds up forever, yet never reaches a tempo too fast to play or hear" (0:00). Personal investigation ("I was quite confused, so I went home and studied it", 0:20). Isolated minimal example first: basic Risset rhythm with three layers, each described while heard (0:40-1:00). Connects to the known pitch version (Shepard tone, 1:00-1:21) and a visual analogy (Penrose staircase, 1:41). Extracts the shared principle "fading something out so your ear loses track of it" (1:41). Four numbered tricks, then his own recreation (6:10) and honest limits "there are other things going on I just can't pick up on" (7:17).
- Pacing: 172 wpm, 7.4 cuts/min, text 70%; biggest view count in the set (1.76M). Template: famous media moment + illusion + minimal model + rebuild.

### #164 e-nMQNTTqOc — FM Ratios are not so hard — Scotricc (14:49, 71k, 2025)
- Topic: FM ratio patterns: 1:1, 2:1 (square-like), 3:1, 4:1, high modulator = metallic; higher carrier ratios; routing.
- Teaching: myth-correction hook: a synth maker claims FM is "unintuitive and unpredictable"; "I get the unintuitive part, but I don't agree it's unpredictable" (0:00-0:40). Defines ratios by contrast with semitones and asks "do you really want to think about what note 4,938 Hz is?" (1:41-2:01). Ratio = timbre catalogue with genre/pop-culture anchors (Top Gun "Iceman", "Beat It", 6:04). Rules of thumb (6:52, 8:33).
- Pacing: 132 wpm, 19 [Music]; self-deprecating ("I'm terrible at demoing stuff", 12:25).

### #165 yKYFn4_L6Nc — Physical Modeling Synthesis Pt. 1 — Astrobear Music (21:07, 8k, 2024)
- Topic: Karplus-Strong in Serum (noise click + comb filter), string physics (reflection at nut/bridge, energy loss), coupled waveguides in Max for Live.
- Teaching: realism proof first (Pianoteq, 0:20-1:04). Builds the minimal patch, then promises the theory ("if you don't know what comb L6+ is, just wait for the next section", 1:44). Low-pass in the loop = palm-muted vs bright guitar (2:28-2:48) = parameter-to-percept mapping. Hand-drawn string diagram (8:14).
- Pacing: 152 wpm, 0.4 cuts/min, unscripted ("um").

### #166 jF9hu1LeV44 — Exploring Organic Resonances in Synthesizers — Astrobear Music (14:45, 2k, 2024)
- Topic: coupled waveguides vs isolated EQ resonances; synthetic flute = sine + noise + coupled waveguide.
- Teaching: reveals how simple the source is: "it sounds like white noise and a sine wave because that's exactly what it is" (0:20). Recap of last week (3:05). Compare same patch through EQ resonances vs coupled waveguide (6:40) = controlled comparison. Isolated state "pretty ugly, right?" (12:02).

### #167 0w0mG9xujnQ — Designing Cymbals in FL Studio (Adapting Zion Jaymes' Technique) — SIIK (5:14, 3k, 2025)
- Follow-on/port of 121 to FL Studio (ReaStream feedback loop). Hook "what if I tell you this is not a cymbal at all?" (0:00). Credits the source and says "watch his video for the DSP" (0:20) = scoped as implementation only. Block-diagram caption (0:43: stick sound -> dispersion -> delay line -> distortion). 210 wpm.

### #168 IuAsR-89mL8 — Make Chords That Vibe Using The Wormhole Method (Episode 2) — Jaron Lopez (22:57, 351k, 2026)
- Topic: Cm11 <-> Ebm11, common tones, voicings, rhythm, melody from common tones, drums, bass.
- Teaching: same coined method as 118, now with named metaphors for common tones: "harmonic quantum entanglement — there's always something bridging them" (3:34), "think of common tones as your harmonic and melodic hovercraft" (4:58), offbeat chords "like a rock that keeps skipping on water" (12:55). Build rule spoken note by note with skips (1:23-1:44). "Let's hear it again" re-listens (7:41).
- Pacing: 135 wpm, 73 [Music] tags; chord-name captions (text 76%).
