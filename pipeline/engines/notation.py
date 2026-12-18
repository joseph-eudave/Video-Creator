"""Sheet music for "score" beats: a few notes or chords engraved by MuseScore 4 (GPL tool; the image is ours).

  {"type":"score","notes":["C4","E4","G4","C5"],"label":"C major arpeggio"}
  {"type":"score","chords":[["C4","E4","G4"],["F4","A4","C5"],["G4","B4","D5"]],"names":["I","IV","V"]}

This module is plain Python: it checks the beat, writes MusicXML (bars, ties across barlines, key-aware
accidentals), runs the MuseScore CLI headless (`MuseScore4.exe -o score.png -T 24 -r 600 in.musicxml`), turns the
black-on-white page into stage-coloured ink on transparency and caches it in library/renders/scores/<hash>/.
The visuals stage lays it over the Manim render (visuals/overlays.py) like a Blender clip, as a still.
Without MuseScore the beat falls back to the keyboard visual with the same notes (lesson_scene.b_score).

Open source considered (CLAUDE.md "open source first"):
- MuseScore 4 CLI: used. Best engraving, headless PNG export with trim; ~3 s a score. GPL-3, output is ours.
- music21 (BSD): not used. It would write the MusicXML, but pulls in matplotlib and more for what is ~100 lines
  over a deliberately small vocabulary; MuseScore does all the engraving (beams, stems, spacing).
- Verovio (LGPL): tried as the no-MuseScore fallback; its SVG uses <text> and glyph <use>, which the Manim/Cairo
  rasteriser in this pipeline drops (staff lines and noteheads went missing), so it was not adopted.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

NOTE_RE = re.compile(r"^([A-Ga-g])([#b]?)(-?\d)$")
DIV = 4                                                     # divisions per quarter: sixteenth resolution
TIMES = {"4/4": (4, 4), "3/4": (3, 4), "2/4": (2, 4), "6/8": (6, 8)}
MAJOR = {"Cb": -7, "Gb": -6, "Db": -5, "Ab": -4, "Eb": -3, "Bb": -2, "F": -1, "C": 0, "G": 1, "D": 2, "A": 3,
         "E": 4, "B": 5, "F#": 6, "C#": 7}
MINOR = {k: v for k, v in zip(("Abm", "Ebm", "Bbm", "Fm", "Cm", "Gm", "Dm", "Am", "Em", "Bm", "F#m", "C#m", "G#m",
                                 "D#m", "A#m"), range(-7, 8))}
KEYS = {**MAJOR, **MINOR}
CLEFS = ("auto", "treble", "bass")
DURS = (0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4)                  # in quarter notes (a writer picks one of these)
TYPES = {16: ("whole", 0), 12: ("half", 1), 8: ("half", 0), 6: ("quarter", 1), 4: ("quarter", 0),
         3: ("eighth", 1), 2: ("eighth", 0), 1: ("16th", 0)}
SHARP_ORDER, FLAT_ORDER = "FCGDAEB", "BEADGCF"
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
MAX_EVENTS = 16
INK = "#F4F1EA"                                             # lesson_scene.INK: notation sits on the stage colour
# Layout for a phone-shaped frame: MuseScore justifies a system to the page width, so a whole score on one A4 line
# came out as a 4209x318 strip. A narrow page and a new system every 2 bars give ~1000x800 px at 300 dpi.
BARS_PER_SYSTEM = 2
PAGE_TENTHS = 480
DEFAULTS = ("<defaults><scaling><millimeters>7</millimeters><tenths>40</tenths></scaling><page-layout>"
            "<page-height>3000</page-height><page-width>{w}</page-width><page-margins type=\"both\"><left-margin>0"
            "</left-margin><right-margin>0</right-margin><top-margin>0</top-margin><bottom-margin>0</bottom-margin>"
            "</page-margins></page-layout></defaults>")
# MuseScore ignores MusicXML's system distances and bar-number hints; this style file sets them (no indent, no bar
# numbers, no vertical spread over the tall page, no header/footer).
STYLE = Path(__file__).with_name("notation.mss")

DOC = """  {"type":"score","notes":["C4","E4","G4","C5"],"label":"short"}  sheet music (MuseScore) for a melody or scale;
     or {"type":"score","chords":[["C4","E4","G4"],["F4","A4","C5"]],"names":["I","IV"]} for chords.
     Up to 16 notes or chords; "r" is a rest. Optional: "durations" in beats, one each, from 0.25 0.5 0.75 1 1.5 2
     3 4 (default: notes 1, chords a whole bar); "key" (C G D A E B F Bb Eb Ab Db, minors Am Em Dm Gm Cm ...);
     "time" (4/4 3/4 2/4 6/8); "clef" (treble, bass; default from the notes); "names" (max 6 characters each,
     printed under the notes: chord names, Roman numerals, scale degrees). Use it when the lesson is about how
     music is written: intervals, scales, chords, rhythm. Pair it with a demo that plays the same notes."""


def _pitch(n) -> tuple[str, int, int] | None:
    """'F#4' -> ('F', 1, 4); 'r' -> None."""
    m = NOTE_RE.match(str(n).strip())
    if not m:
        raise ValueError(f"bad note {n!r}")
    return m.group(1).upper(), {"#": 1, "b": -1, "": 0}[m.group(2)], int(m.group(3))


def _midi(p) -> int:
    return STEP[p[0]] + p[1] + 12 * (p[2] + 1)


def events(beat: dict) -> list[list]:
    """[[pitches...] (empty = rest), ...] from notes or chords."""
    if beat.get("chords"):
        return [[] if c in ("r", ["r"], []) else [_pitch(n) for n in (c if isinstance(c, list) else [c])]
                for c in beat["chords"]]
    return [[] if str(n).lower() == "r" else [_pitch(n)] for n in beat.get("notes") or []]


def check(beat: dict) -> list[str]:
    errs = []
    has_n, has_c = bool(beat.get("notes")), bool(beat.get("chords"))
    if has_n == has_c:
        return ["score needs notes or chords (one of them)"]
    seq = beat.get("chords") if has_c else beat.get("notes")
    if not isinstance(seq, list):
        return ["score notes/chords must be a list"]
    if len(seq) > MAX_EVENTS:
        errs.append(f"score shows at most {MAX_EVENTS} notes or chords")
    for i, ev in enumerate(seq):
        for n in (ev if isinstance(ev, list) else [ev]):
            if str(n).lower() != "r" and not NOTE_RE.match(str(n).strip()):
                errs.append(f"score note {n!r} must look like C4, F#3, Bb2 or r")
        if has_c and isinstance(ev, list) and len(ev) > 6:
            errs.append(f"score chord {i} has more than 6 notes")
    d = beat.get("durations")
    if d is not None and (not isinstance(d, list) or len(d) != len(seq) or any(v not in DURS for v in d)):
        errs.append(f"score durations: one per note, each one of {', '.join(str(v) for v in DURS)}")
    if beat.get("key", "C") not in KEYS:
        errs.append(f"score key {beat.get('key')!r} is not one of {', '.join(KEYS)}")
    if beat.get("time", "4/4") not in TIMES:
        errs.append(f"score time {beat.get('time')!r} is not one of {', '.join(TIMES)}")
    if beat.get("clef", "auto") not in CLEFS:
        errs.append(f"score clef {beat.get('clef')!r} is not one of {', '.join(CLEFS)}")
    names = beat.get("names")
    if names is not None and (not isinstance(names, list) or len(names) > len(seq)
                              or any(len(str(x)) > 6 for x in names)):
        errs.append("score names: at most one per note, max 6 characters each")
    return errs


def _pieces(units: int) -> list[int]:
    """A length in divisions as notatable pieces (largest first): 5 -> [4, 1], 10 -> [8, 2]."""
    out = []
    while units > 0:
        p = next(v for v in sorted(TYPES, reverse=True) if v <= units)
        out.append(p)
        units -= p
    return out


def _key_alters(fifths: int) -> dict:
    alt = {s: 0 for s in "CDEFGAB"}
    for s in (SHARP_ORDER[:fifths] if fifths > 0 else FLAT_ORDER[:-fifths]):
        alt[s] = 1 if fifths > 0 else -1
    return alt


def musicxml(beat: dict) -> str:
    """MusicXML 4.0 for the beat: one part, no title, bars filled in order, ties where a note crosses a bar."""
    evs = events(beat)
    beats_, beat_type = TIMES[beat.get("time", "4/4")]
    bar = beats_ * DIV * 4 // beat_type
    dflt = bar / DIV if beat.get("chords") else 1
    durs = [int(round(float(d) * DIV)) for d in (beat.get("durations") or [dflt] * len(evs))]
    fifths = KEYS[beat.get("key", "C")]
    clef = beat.get("clef", "auto")
    if clef == "auto":
        ps = [_midi(p) for ev in evs for p in ev]
        clef = "bass" if ps and sum(ps) / len(ps) < 57 else "treble"
    names = [str(x) for x in (beat.get("names") or [])]
    measures, cur, room = [], [], bar
    for i, (ev, units) in enumerate(zip(evs, durs)):
        first = True
        while units > 0:
            take = min(units, room)
            pieces = _pieces(take)
            for j, pc in enumerate(pieces):
                tie_start = units - pc > 0
                cur.append({"ev": ev, "units": pc, "tie_stop": not first, "tie_start": tie_start,
                            "name": names[i] if first and i < len(names) else None})
                first = False
                units -= pc
            room -= take
            if room == 0:
                measures.append(cur)
                cur, room = [], bar
    if cur:                                                  # pad the last bar with a rest
        for pc in _pieces(room):
            cur.append({"ev": [], "units": pc, "tie_stop": False, "tie_start": False, "name": None})
        measures.append(cur)
    key_alt = _key_alters(fifths)
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" '
           '"http://www.musicxml.org/dtds/partwise.dtd">',
           '<score-partwise version="4.0">' + DEFAULTS.format(w=PAGE_TENTHS) + '<part-list><score-part id="P1"><part-name print-object="no">'
           '</part-name></score-part></part-list><part id="P1">']
    for mi, notes in enumerate(measures, start=1):
        out.append(f'<measure number="{mi}">')
        if mi > 1 and (mi - 1) % BARS_PER_SYSTEM == 0:
            out.append('<print new-system="yes"/>')
        if mi == 1:
            sign, line = ("G", 2) if clef == "treble" else ("F", 4)
            out.append(f"<attributes><divisions>{DIV}</divisions><key><fifths>{fifths}</fifths></key>"
                       f"<time><beats>{beats_}</beats><beat-type>{beat_type}</beat-type></time>"
                       f"<clef><sign>{sign}</sign><line>{line}</line></clef></attributes>")
        shown = {}                                           # (step, octave) -> alter shown in this bar
        for nt in notes:
            typ, dots = TYPES[nt["units"]]
            tail = f"<type>{typ}</type>" + "<dot/>" * dots
            if not nt["ev"]:
                out.append(f"<note><rest/><duration>{nt['units']}</duration>{tail}</note>")
                continue
            for k, (step, alter, octave) in enumerate(sorted(nt["ev"], key=_midi)):
                acc = ""
                expected = shown.get((step, octave), key_alt[step])
                if alter != expected and not nt["tie_stop"]:
                    acc = "<accidental>" + {1: "sharp", -1: "flat", 0: "natural"}[alter] + "</accidental>"
                    shown[(step, octave)] = alter
                ties = ("<tie type=\"stop\"/>" if nt["tie_stop"] else "") + ("<tie type=\"start\"/>" if nt["tie_start"] else "")
                tied = ("<tied type=\"stop\"/>" if nt["tie_stop"] else "") + ("<tied type=\"start\"/>" if nt["tie_start"] else "")
                alter_x = f"<alter>{alter}</alter>" if alter else ""
                lyric = f"<lyric><text>{escape(nt['name'])}</text></lyric>" if nt["name"] and k == 0 else ""
                out.append(f"<note>{'<chord/>' if k else ''}<pitch><step>{step}</step>{alter_x}<octave>{octave}"
                           f"</octave></pitch><duration>{nt['units']}</duration>{ties}{tail}{acc}"
                           f"{'<notations>' + tied + '</notations>' if tied else ''}{lyric}</note>")
        out.append("</measure>")
    out.append("</part></score-partwise>")
    return "".join(out)


def keyboard_notes(beat: dict) -> list[str]:
    """The notes for the keyboard fallback: every pitch once, lowest first, at most 8."""
    seen = []
    for ev in events(beat):
        for p in ev:
            name = p[0] + {1: "#", -1: "b", 0: ""}[p[1]] + str(p[2])
            if name not in seen:
                seen.append(name)
    return sorted(seen, key=lambda n: _midi(_pitch(n)))[:8]


def exe(cfg: dict) -> str | None:
    """MuseScore: engines.visuals.musescore.exe, else PATH (MuseScore4, mscore), else the default install."""
    from core import config
    ms = cfg.get("engines", {}).get("visuals", {}).get("musescore", {})
    if ms.get("enabled") is False:
        return None
    cands = [config.local(ms["exe"]) if ms.get("exe") else None, config.find_tool("MuseScore4"),
             config.find_tool("mscore"), Path("C:/Program Files/MuseScore 4/bin/MuseScore4.exe")]
    for c in cands:
        if c and Path(c).exists():
            return str(c)
    return None


def command(musescore: str, xml: Path, png: Path, dpi: int = 300) -> list[str]:
    return [musescore, "-S", str(STYLE), "-o", str(png), "-T", "24", "-r", str(dpi), str(xml)]


def ink(src: Path, dst: Path, colour: str = INK) -> tuple[int, int]:
    """Black-on-white (or on transparency) engraving -> colour on transparency; alpha from darkness."""
    from PIL import Image
    im = Image.open(src).convert("RGBA")
    r, g, b, a = im.split()
    lum = Image.merge("RGB", (r, g, b)).convert("L")
    alpha = Image.eval(lum, lambda v: 255 - v)
    alpha = Image.composite(alpha, Image.new("L", im.size, 0), a)          # transparent stays transparent
    rgb = tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))
    out = Image.new("RGBA", im.size, rgb + (0,))
    out.putalpha(alpha)
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst)
    return out.size


def key(beat: dict, colour: str = INK) -> str:
    raw = {"xml": musicxml(beat), "colour": colour, "script": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12],
           "style": hashlib.sha256(STYLE.read_bytes()).hexdigest()[:12]}
    return hashlib.sha256(json.dumps(raw, sort_keys=True).encode()).hexdigest()[:16]


def render(cfg: dict, beat: dict, lib: Path, log=print, timeout: int = 120) -> dict | None:
    """A score beat as a still overlay clip {"frames", "fps", "w", "h", "loop": True, "records"} or None."""
    if check(beat):
        log("score: not rendered: " + "; ".join(check(beat)))
        return None
    ms = exe(cfg)
    if not ms:
        log("score: MuseScore not found; showing the notes on a keyboard instead")
        return None
    out = lib / "renders" / "scores" / key(beat)
    png = out / "score.png"
    if not png.exists():
        tmp = out.with_name(out.name + ".tmp")
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        (tmp / "score.musicxml").write_text(musicxml(beat), encoding="utf-8")
        try:
            r = subprocess.run(command(ms, tmp / "score.musicxml", tmp / "page.png"), capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=timeout)
        except (subprocess.SubprocessError, OSError) as e:
            log(f"score: MuseScore failed ({e})")
            return None
        pages = sorted(tmp.glob("page*.png"))
        if r.returncode or not pages:
            log(f"score: MuseScore exit {r.returncode}: {(r.stderr or r.stdout or '').strip()[-300:]}")
            return None
        if len(pages) > 1:
            log(f"score: {len(pages)} pages; showing the first (keep scores to a few bars)")
        ink(pages[0], tmp / "score.png")
        shutil.rmtree(out, ignore_errors=True)
        tmp.rename(out)
    from PIL import Image
    w, h = Image.open(png).size
    return {"frames": str(png), "fps": 24, "w": w, "h": h, "loop": True, "records": [{
        "path": str(out), "licence": "own-render", "commercial_ok": True, "engine": "musescore",
        "source_url": "https://musescore.org/en/about",
        "note": "engraved by MuseScore 4 (GPL tool; the image is ours) from notes in our script"}]}
