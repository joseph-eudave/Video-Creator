# Sinwave Topic 2: Loudness, decibels and hearing (6 video briefs)
Rule: every number below is sourced; keep it as written. "calc." = worked out from the formula on the cited page.
Rules from Topic 1 builds: every fact listed must reach the voice or the screen (lesson 1.4 dropped helium); all on-screen labels in the lesson's own language, never mixed.
Overlap: 1.5 already said +6 dB, +10 dB and 0 dB SPL = 20 uPa. 2.2 and 2.3 go deeper; use a new hook, not 1.5's.

2.1 Why we use decibels (4-5 min)
Promise: one small number can stand for a huge range.
Facts: a decibel describes a ratio on a log scale; level difference = 10 log(P2/P1) dB for powers; for pressures 20 log(p2/p1), because power goes with pressure squared; a level means nothing without a stated reference; calc.: 10x power = +10 dB, 100x = +20 dB, 1,000,000x = +60 dB.
Avoid: "the decibel is a unit of loudness" (it is a ratio; loudness is perceived, see 2.2 and 2.4).
Src: J. Wolfe, Music Acoustics, UNSW Sydney ("What is a decibel").

2.2 +3, +6 and +10 dB (4 min)
Promise: which of the three really sounds twice as loud.
Facts: 2x power = about +3 dB (10 log 2 = 3); 2x pressure = about +6 dB (20 log 2 = 6); above about 40 phons, about +10 dB is heard as roughly twice as loud; sones: 1 sone = 40 phons, 2 sones = 50 phons, 4 sones = 60 phons.
Avoid: "+3 dB is twice as loud"; "+6 dB is twice as loud"; giving +10 dB without "about" and the 40-phon condition.
Src: J. Wolfe, UNSW Sydney ("What is a decibel").

2.3 0 dB is not silence (3 min)
Promise: what zero actually means on a sound meter.
Facts: dB SPL in air is measured against 20 uPa, about the limit of the ear's sensitivity in its most sensitive range; 0 dB SPL means the pressure equals that reference, not no sound; calc.: a sound below 20 uPa has a negative dB SPL, 20 log(p/20 uPa); UNSW calls 86 dB loud but not dangerous if brief, and 110 dB dangerously loud but survivable.
Avoid: "0 dB is silence"; tables of everyday sounds (conversation, jets) unless each level has its own source (UNSW gives none).
Src: J. Wolfe, UNSW Sydney ("What is a decibel").

2.4 Your ears are not flat (4-5 min)
Promise: why bass needs more level to sound as loud.
Facts: equal-loudness contours join the levels where pure tones of different frequencies sound equally loud; current standard ISO 226:2023 covers 20 Hz-12.5 kHz, from listeners aged 18-25; the ear is much more sensitive from about 1 kHz to 7 kHz than at very low or very high frequencies; at 1 kHz phons = dB SPL by definition; curves get flatter at high levels; dB(A) roughly follows the inverse of the 40-phon curve, dB(C) is flatter and suits moderate to high levels.
Avoid: "dB(A) measures loudness"; Fletcher-Munson or the 2003 curves called the current standard; exact curve shapes unless drawn from ISO 226:2023 data (see note).
Src: ISO 226:2023 (catalog page); J. Wolfe, UNSW Sydney ("What is a decibel").

2.5 The range of hearing (3 min)
Promise: why "20 Hz to 20 kHz" isn't true for most people.
Facts: hearing is usually given as 20 Hz-20 kHz, which Xiph.org calls generous; the threshold of hearing rises with age and hearing loss; age-related loss most often hits high sounds first, low sounds often unaffected; in the US about 1 in 3 adults aged 65-74 has hearing loss, and nearly half of those over 75 have trouble hearing.
Avoid: "everyone hears up to 20 kHz"; a hearing test promised to work on phone speakers; loud test tones (keep any tone moderate); presenting the US figure as worldwide.
Src: Xiph.org ("24/192 music downloads"); Johns Hopkins Medicine (presbycusis); NIDCD (NIH).

2.6 How loud is too loud (3-4 min)
Promise: level and time together decide the risk.
Facts: WHO weekly safe listening times: 80 dB 40 h, 85 dB 12.5 h, 90 dB 4 h, 100 dB 20 min, 110 dB 2.5 min, 120 dB 12 s; calc.: the WHO times halve for about every 3 dB added; NIOSH worker limit: 85 dBA averaged over an 8-hour shift, 3 dB exchange rate; NIOSH rule of thumb: if you must raise your voice to talk to someone at arm's length, the noise may be hazardous.
Avoid: mixing WHO weekly times with the NIOSH per-shift limit on one chart; the OSHA 90 dBA figure (not in these sources); promising any level is safe for everyone; loud demo audio.
Src: WHO safe listening guidance; NIOSH (CDC).

Notes for Joseph
- Topic 2 has 6 lessons in the fact sheets (2.1-2.6), not 5.
- 2.4: ISO 226:2023 is a paid standard; only its catalog page was read. Without its data, draw curves as a labelled sketch ("shape only") or skip them.
- 2.6 is health information; end with a plain "see a professional if worried" line rather than a guarantee.
- "Halve for about every 3 dB" is approximate: the WHO steps from 90 to 120 dB fall by 8x to 12.5x per 10 dB, not exactly 10x.
