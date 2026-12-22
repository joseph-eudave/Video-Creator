"""Generic lesson scene: renders a script's visual beats with no hand-written scene code (M3).

Each segment carries a `visual` beat in the DSL below. The scene builds it in the stage area,
holds it for the segment's fitted duration (VC_TIMING), burns in the narration as captions,
and takes its look from the lesson's variation (layout, accent, pacing).

Beat types (all fields optional unless marked *):
  statement  {text*, sub}                         big sentence, the hook default
  equation   {tex*, note}                         LaTeX, written on
  plot       {expr*, x: [min,max], y: [min,max], label, x_label, y_label}
             expr uses x and numpy names: sin, cos, exp, log, sqrt, pi, abs, ...
  sum_of     {terms*: [expr...], x, labels, colors}       a curve split into the terms that add up to it
  bars       {labels*, values*, unit, colors}             bar chart, grows in
  compare    {left*: {title, text}, right*: {...}}
  steps      {items*: [short labels]}             items revealed one by one
  number     {value*, unit, label}                big counter
  timeline   {events*: [{at, label}]}
  keep       {}                                   keep the previous beat on screen (emphasis only)
  keyboard   {notes*: ["C4","E4","G4"], range, labels, label, colors}   piano keys with notes lit
  diagram    {nodes*: ["Mic","EQ","Compressor"], direction: right|down, highlight: index}   boxes + arrows
  manim      {code*}                              free-form fallback, allow-listed (visuals/freeform.py)
  icon       {name*, label, sub}                  an icon of a real thing (visuals/assets.py fetched it as a PNG)
  icons      {names*: [2-4], labels, connect}     icons in a row, revealed one by one
  image      {query*, label}                      a Commons photo with a slow zoom and its credit line
  object     {shape: coin|block, icon, model, label}   a Blender turntable laid over the render (visuals/overlays.py)
  title      {text*, preset}                      an EffectCraft kinetic title laid over the render
Script-level "anchor" {type: keyboard|icon|image, from, to, place}: one object stays on screen for a range of
segments while the beats use the rest of the stage; keyboard beats in the range relight the anchored keyboard.
Icons, photos and overlay clips come from the manifest the visuals stage writes (VC_ASSETS); anything missing
falls back to text, so a render never fails for a picture.
  live audio (need the segment's "demo"): scope, spectrum, spectrogram, waveform, envelope, chain, meter,
             or live {panels: [two of those], titles}. They move with the demo sound (visuals/live.py).

Run by pipeline/vc.py with VC_SCRIPT, VC_TIMING, VC_ORIENTATION. By hand:
  VC_SCRIPT=script.en.json manim -ql lesson_scene.py Lesson
"""

from __future__ import annotations

import json
import os
import textwrap
from pathlib import Path

import sys

import numpy as np
import re
from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import live  # noqa: E402
from beats import anchor_range, repair as repair_beats, short_text, split_stage  # noqa: E402
from sound import recipe as rcp  # noqa: E402

SCRIPT = json.loads(Path(os.environ["VC_SCRIPT"]).read_text(encoding="utf-8-sig"))
TIMING = json.loads(Path(os.environ["VC_TIMING"]).read_text(encoding="utf-8")) if os.environ.get("VC_TIMING") else None
ORIENT = os.environ.get("VC_ORIENTATION", SCRIPT.get("orientation", "vertical"))
VAR = json.loads(os.environ["VC_VARIATION"]) if os.environ.get("VC_VARIATION") else SCRIPT.get("variation", {})
SEGS = SCRIPT["segments"]
DUR = ({s["id"]: s["fit_s"] for s in TIMING["segments"]} if TIMING
       else {s["id"]: float(s.get("fit_s", s.get("duration_s", 5))) for s in SEGS})
CAPTIONS = os.environ.get("VC_CAPTIONS", "1") != "0"
ONLY = os.environ.get("VC_ONLY") or None          # scene board preview: render this one segment alone
# cold open (hooks.cold_open): the first scene's picture is already there at frame 0, so a viewer scrolling with the
# sound off sees what is happening before a word is said; the rest of that scene still moves as written
COLD_OPEN = os.environ.get("VC_COLD_OPEN", "0") == "1"
FALLBACK_FILE = Path(os.environ["VC_FALLBACKS"]) if os.environ.get("VC_FALLBACKS") else None
FALLBACKS: list[dict] = []        # beats that could not be drawn and became text; the build stage reads this file


def note_fallback(sid, kind, why):
    FALLBACKS.append({"id": sid, "type": kind, "why": str(why)[:300]})
    print(f"[lesson_scene] {sid}: beat {kind} failed ({why}); showing a statement instead")
    if FALLBACK_FILE is not None:
        FALLBACK_FILE.parent.mkdir(parents=True, exist_ok=True)
        FALLBACK_FILE.write_text(json.dumps(FALLBACKS, indent=1, ensure_ascii=False), encoding="utf-8")
DEMO_DIR = Path(os.environ["VC_DEMO_DIR"]) if os.environ.get("VC_DEMO_DIR") else None
DEMO_T = ({s["id"]: (s["demo_start_s"], s["demo_s"]) for s in TIMING["segments"] if "demo_start_s" in s}
          if TIMING else {})
from core.captions import active_word, glyph_spans, scene_cues  # noqa: E402 - same splitter as the .srt files
CAPTION_STYLE = os.environ.get("VC_CAPTION_STYLE", "phrase")     # "words": light up the word being said
WORDS = (json.loads(Path(os.environ["VC_WORDS"]).read_text(encoding="utf-8")).get("words")
         if os.environ.get("VC_WORDS") and Path(os.environ["VC_WORDS"]).exists() else None)
CUES = scene_cues(TIMING, SCRIPT, int(os.environ.get("VC_CAPTION_CHARS", "26")),
                  int(os.environ.get("VC_CAPTION_LINES", "1")), words=WORDS, with_words=CAPTION_STYLE == "words")
LIVE_TYPES = ("scope", "spectrum", "spectrogram", "waveform", "envelope", "chain", "meter")

# brand (plan/brand-direction.md): navy ground, amber primary accent, mint/coral secondary
BG, INK, MUTED = "#0F1726", "#F4F1EA", "#9AA6B8"
ACCENTS = {"amber": "#FF9F1C", "mint": "#4FD1A5", "coral": "#FF6B6B"}
# the brand kit (core/brand.py, Settings > Brand kit) when it differs from these: colours and font families
BRAND = json.loads(os.environ["VC_BRAND"]) if os.environ.get("VC_BRAND") else {}
if BRAND:
    BG, INK, MUTED = BRAND.get("background", BG), BRAND.get("text", INK), BRAND.get("muted", MUTED)
    ACCENTS = {"amber": BRAND.get("accent", ACCENTS["amber"]), "mint": BRAND.get("accent2", ACCENTS["mint"]),
               "coral": BRAND.get("accent3", ACCENTS["coral"])}
TITLE_FONT = (BRAND.get("fonts") or {}).get("title") or ""
CAPTION_FONT = (BRAND.get("fonts") or {}).get("captions") or TITLE_FONT
ACC = ACCENTS.get(VAR.get("accent", "amber"), ACCENTS["amber"])
PALETTE = [ACC] + [c for c in (ACCENTS["amber"], ACCENTS["mint"], "#6AA9FF", ACCENTS["coral"]) if c != ACC]
PACE = 0.75 if VAR.get("pacing") == "brisk" else 1.0       # animation run-time factor
LAYOUT = VAR.get("layout", "center_stage")

if ORIENT == "vertical":
    config.pixel_width, config.pixel_height = 1080, 1920
    config.frame_width = 8.0
    config.frame_height = 8.0 * 1920 / 1080
    STAGE_W, STAGE_H, STAGE_Y, CAP_Y, TITLE_Y, WRAP = 7.0, 7.6, 0.9, -4.3, 6.3, 30
else:
    config.pixel_width, config.pixel_height = 1920, 1080
    config.frame_width = 14.2
    config.frame_height = 14.2 * 1080 / 1920
    STAGE_W, STAGE_H, STAGE_Y, CAP_Y, TITLE_Y, WRAP = 12.0, 5.2, 0.3, -3.2, 3.4, 60
config.background_color = BG
STAGE_X = 0.0
FULL_STAGE = (STAGE_W, STAGE_H, STAGE_X, STAGE_Y)
ASSETS = json.loads(Path(os.environ["VC_ASSETS"]).read_text(encoding="utf-8")) if os.environ.get("VC_ASSETS") else {}
OVERLAYS_OUT = Path(os.environ["VC_OVERLAYS"]) if os.environ.get("VC_OVERLAYS") else None
ANCHOR, ANCHOR_IDS = anchor_range(SCRIPT)
if "opengl" in str(config.renderer).lower():                   # ImageMobject is not converted for OpenGL in 0.22
    from manim.mobject.opengl.opengl_image_mobject import OpenGLImageMobject as Img
else:
    Img = ImageMobject


def C():
    """Centre of the stage area beats draw in (the whole stage, or the part an anchor leaves free)."""
    return np.array([STAGE_X, STAGE_Y, 0.0])


def is_img(m) -> bool:
    return isinstance(m, (Img, ImageMobject))


def fades(m, into: bool, shift=None):
    """Fade animations that also work for photos and icons: OpenGL images cannot be transformed (FadeIn/FadeOut
    crash on them in Manim 0.22), so image parts fade through their opacity; everything else fades as usual."""
    if m is None:
        return []
    parts = list(m.submobjects) if isinstance(m, Group) and not isinstance(m, VGroup) else [m]
    out = []
    for q in parts:
        if is_img(q):
            out.append(UpdateFromAlphaFunc(q, (lambda x, a: x.set_opacity(a)) if into else (lambda x, a: x.set_opacity(1 - a))))
        else:
            kw = {"shift": shift} if shift is not None else {}
            out.append(FadeIn(q, **kw) if into else FadeOut(q, **kw))
    return out

from safe_expr import SAFE_NAMES, f_of  # noqa: E402,F401 - expression strings -> functions, allow-listed


_GLYPHS = {"⅐": "1/7", "⅑": "1/9", "⅒": "1/10", "⅙": "1/6", "⅛": "1/8", "⅚": "5/6", "⅜": "3/8", "⅝": "5/8",
           "⅞": "7/8", "⅖": "2/5", "⅗": "3/5", "⅘": "4/5"}


def z(m, n: int):
    """z-index where the renderer has one (Cairo). OpenGL mobjects have none: they draw in the order they were
    added, and the scene adds captions and labels after the picture, so they still land on top."""
    return m.set_z_index(n) if hasattr(m, "set_z_index") else m


def T(text, size=34, color=INK, weight=NORMAL, width=None, font=None):
    """Wrapped text. Fraction glyphs the fonts lack (they render as white boxes) are spelled out."""
    width = width or STAGE_W
    text = "".join(_GLYPHS.get(ch, ch) for ch in str(text))
    lines = textwrap.wrap(str(text), max(8, int(width * 118 / size)), break_long_words=False, break_on_hyphens=False)
    font = font if font is not None else TITLE_FONT
    g = VGroup(*[Text(line, font_size=size, color=color, weight=weight, **({"font": font} if font else {}))
                 for line in lines]).arrange(DOWN, buff=0.14)
    for t, line in zip(g, lines):
        t.src = line                         # the line as written (Text.text is altered): word-by-word captions
    if g.width > width:
        g.scale_to_fit_width(width)
    return g


FLOOR = None      # top of this segment's caption block (+ margin): visuals stay above it


def room() -> float:
    """Height a visual centred on the stage may use without reaching the current captions."""
    return STAGE_H if FLOOR is None else max(2.0, min(STAGE_H, 2 * (STAGE_Y - FLOOR)))


def fit(m: Mobject, w=None, h=None):
    w, h = w or STAGE_W, min(h or STAGE_H, room())
    if m.width > w:
        m.scale_to_fit_width(w)
    if m.height > h:
        m.scale_to_fit_height(h)
    return m


_BAD_CITE = re.compile(r"check|comput|calculat|verif|derived|manim|code|script|segment|=|≈|\bwhich is\b|"
                       r"comprobad|calculad|verificad|código", re.I)


def good_cite(cite) -> str | None:
    """A source line names a publication or organisation ("NASA, 2023", "Wikipedia, Loudspeaker"). Fact-checker
    notes about how a number was verified ("Checked against the Manim code...", "18.85 = 6π") are not sources:
    they never reach the screen."""
    c = str(cite or "").strip().strip(".")
    if not c or len(c) > 48 or _BAD_CITE.search(c):
        return None
    return c


class Lesson(Scene):
    def construct(self):
        if FALLBACK_FILE is not None and FALLBACK_FILE.exists():
            FALLBACK_FILE.unlink()                                # a fresh render starts with a clean record
        title_text = SCRIPT.get("ui", {}).get("title") or SCRIPT.get("title", "")
        self.title = T(title_text, 30, MUTED, BOLD).move_to(UP * TITLE_Y) if title_text else None
        if self.title is not None:
            self.add(self.title)                                  # hook first: no intro animation
        self.current = None
        self.instant = 0                                          # plays left to show at once (cold open)
        self.anchor_on, self.anchor_m, self.akb, self.overlays = False, None, None, []
        ids = [x["id"] for x in SEGS]
        # a segment rendered alone (scene-by-scene build, scene board) whose anchor was already on screen in the
        # segment before: show it at once, as the whole-lesson render would, instead of fading it in again
        self.anchor_held = bool(ONLY in ANCHOR_IDS and ids.index(ONLY) > 0 and ids[ids.index(ONLY) - 1] in ANCHOR_IDS) \
            if ONLY in ids else False
        for seg in SEGS:
            if ONLY is None or seg["id"] == ONLY:
                self.segment(seg)
        if OVERLAYS_OUT is not None:
            OVERLAYS_OUT.parent.mkdir(parents=True, exist_ok=True)
            OVERLAYS_OUT.write_text(json.dumps(self.overlays, indent=1), encoding="utf-8")

    def play(self, *anims, **kw):
        """A cold-open play lasts one frame: its end state (the picture) is what frame 0 shows."""
        if self.instant > 0:
            self.instant -= 1
            kw["run_time"] = 1.0 / config.frame_rate
        return super().play(*anims, **kw)

    # ---------------------------------------------------------------- timing + captions
    def segment(self, seg):
        sid = seg["id"]
        n = next((k for k, x in enumerate(SEGS) if x is seg), 0) + 1
        print(f"[lesson_scene] segment {n}/{len(SEGS)} {sid}", flush=True)     # the GUI's progress bar reads this
        t0 = self.seg_t0 = self.renderer.time
        cap = self.captions_for(seg) if CAPTIONS else None
        global FLOOR
        FLOOR = cap.cap_top + 0.25 if cap else None
        if cap:
            self.add(cap)
        self.seg_now = seg                                         # citation() asks whether this clip fills the frame
        cite = self.citation(seg.get("cite"), cap)
        if cite is not None:
            self.add(cite)
        beat = seg.get("visual")
        if not beat:                                               # recorded: a missing picture is never silent
            beat = {"type": "statement", "text": (seg.get("on_screen") or [seg["narration"]])[0]}
            note_fallback(sid, None, "the script has no visual for this segment")
        fixed = dict(seg, visual=dict(beat))                       # comparison -> compare, a diagram's items -> nodes
        repair_beats([fixed])
        beat = fixed["visual"]
        self.live_update, self.seg_now = None, seg
        if COLD_OPEN and n == 1:                                   # the anchor's and the beat's entrances
            self.instant = 2 if ANCHOR and sid in ANCHOR_IDS else 1
        if ANCHOR and sid in ANCHOR_IDS:
            self.enter_anchor()
        elif self.anchor_on:
            self.leave_anchor()
        budget = max(0.6, DUR[sid] - 0.4 - (self.renderer.time - t0))
        if sid in DEMO_T:
            budget = max(0.5, min(budget, DEMO_T[sid][0] - 0.15))
        try:
            self.beat(beat, budget)
        except Exception as e:                                     # never lose a lesson to one bad beat
            print(f"[lesson_scene] {sid}: beat {beat.get('type')} failed ({e}); showing a statement instead")
            import traceback                                       # where it failed: the message alone hid it
            print("".join(traceback.format_exception(e)[-4:]).rstrip())
            note_fallback(sid, beat.get("type"), f"{type(e).__name__}: {e}")
            self.swap(fit(T((seg.get("on_screen") or [""])[0] or beat.get("text") or title_text_fallback(seg),
                            40, INK, BOLD)), 0.6)
        self.instant = 0                                           # a wait is a play too: it keeps its length
        self.inspect(sid)
        if self.live_update is not None and sid in DEMO_T:
            start, dur = DEMO_T[sid]
            used = self.renderer.time - t0
            if start - used > 1e-3:
                self.wait(start - used)
            tracker, upd = ValueTracker(0), self.live_update
            self.current.add_updater(lambda m: upd(tracker.get_value()))
            self.play(tracker.animate.set_value(dur), run_time=dur, rate_func=linear)
            self.current.clear_updaters()
        left = DUR[sid] - (self.renderer.time - t0)
        if left > 1e-3:
            self.wait(left)
        if cap:
            cap.clear_updaters()
            self.remove(cap)
        if cite is not None:
            self.remove(cite)

    def inspect(self, sid):
        """Layout check after each beat (M3 render-and-inspect): inside the frame, clear of the captions
        and the title. Problems are printed for the QA stage; the render goes on."""
        if self.current is None:
            return
        m = self.current
        fw, fh = config.frame_width / 2, config.frame_height / 2
        l, r = m.get_left()[0], m.get_right()[0]
        b, t = m.get_bottom()[1], m.get_top()[1]
        probs = []
        if l < -fw + 0.15 or r > fw - 0.15 or b < -fh + 0.15 or t > fh - 0.15:
            probs.append("goes past the frame edge")
        cap_top = CAP_Y + 0.9
        if CAPTIONS and b < cap_top and l < STAGE_W / 2 and r > -STAGE_W / 2:
            probs.append(f"reaches into the caption band (bottom {b:.2f} < {cap_top:.2f})")
        if self.title is not None and t > self.title.get_bottom()[1] - 0.05:
            probs.append("touches the title")
        for p_ in probs:
            print(f"[lesson_scene] layout {sid}: {p_}", flush=True)

    def citation(self, cite, cap):
        """Small source line for a factual claim (segment field `cite`, e.g. "NASA, 2023"), above the captions."""
        cite = good_cite(cite)
        if not cite:
            return None
        label = ("Source: " if SCRIPT.get("language", "en") == "en" else "Fuente: ") + str(cite)
        t = T(label, 20, MUTED, width=STAGE_W * 0.9)
        if ORIENT == "vertical" and self.title is not None:
            # under the title: the band between title and stage is empty on phones, while the band above
            # the captions is where tall visuals (stacked waves, labels) end
            t.next_to(self.title, DOWN, buff=0.16)
        elif cap is not None:
            t.next_to(cap, UP, buff=0.18)
        else:
            t.move_to(UP * (CAP_Y + 0.6))
        if ORIENT != "vertical" and self.fills_frame():            # clear of the scene and its pressure curve
            t.to_corner(DL, buff=0.15)
        return z(t, 10)

    def caption(self, text):
        t = T(text, 28 if ORIENT == "vertical" else 30, WHITE, width=STAGE_W, font=CAPTION_FONT)
        bg = BackgroundRectangle(t, color=BLACK, fill_opacity=0.55, buff=0.18, corner_radius=0.1)
        return z(VGroup(bg, t).move_to(UP * CAP_Y), 10)

    def captions_for(self, seg):
        """A few words at a time, following the voice (CUES), instead of the whole line at once.
        One holder on screen; a time-based updater swaps in the cue that is due. With captions.burned.style
        "words" the word being said is lit in the accent colour, the ones said are white, the rest dimmed."""
        cues = CUES.get(seg["id"]) or [(0.0, seg["narration"])]
        chunks = [(c[0], self.caption(c[1]), c[2] if len(c) > 2 else None) for c in cues]
        # every cue stays in the holder and only its opacity changes: Cairo fixes the list of moving mobjects
        # when a play/wait starts, so a cue removed mid-wait would still be drawn under the next one
        holder = z(VGroup(*[c for _, c, _ in chunks]), 10)
        holder.cap_top = max(c.get_top()[1] for _, c, _ in chunks)
        holder.elapsed, holder.shown, holder.lit = 0.0, 0, None
        spans = [self.word_glyphs(c, starts) for _, c, starts in chunks]

        def show(i, on):
            bg, t = chunks[i][1]
            bg.set_fill(opacity=0.55 if on else 0.0)
            t.set_fill(WHITE, opacity=1.0 if on else 0.0)
        for i in range(1, len(chunks)):
            show(i, False)

        def follow(m, dt):
            m.elapsed += dt
            due = max(i for i, (at, _, _) in enumerate(chunks) if at <= m.elapsed + 1e-6)
            if due != m.shown:
                show(m.shown, False)
                show(due, True)
                m.shown, m.lit = due, None
            if spans[due]:
                k = active_word(chunks[due][2], m.elapsed)
                if k != m.lit:
                    for i, glyphs in enumerate(spans[due]):
                        glyphs.set_fill(ACC if i == k else WHITE, opacity=1.0 if i <= k else 0.45)
                    m.lit = k
        holder.add_updater(follow)
        return holder

    @staticmethod
    def word_glyphs(cap, starts):
        """The glyphs of each word of a caption (VGroup(bg, lines)), or None when it can't be matched
        word for word (then the caption stays plain)."""
        if not starts:
            return None
        lines = cap[1]
        spans = glyph_spans([getattr(ln, "src", "") for ln in lines])
        if len(spans) != len(starts) or any(e > len(lines[li]) for li, _, e in spans):
            return None
        return [VGroup(*lines[li][a:b]) for li, a, b in spans]

    def swap(self, new: Mobject, rt=0.8):
        new.move_to(C()) if not getattr(new, "_placed", False) else None
        if FLOOR is not None and new.get_bottom()[1] < FLOOR and new.height > room():
            new.scale_to_fit_height(room()).move_to([new.get_center()[0], STAGE_Y, 0])
        if is_img(new) or any(is_img(q) for q in new.submobjects):
            for q in [new, *new.submobjects]:
                if is_img(q):
                    q.set_opacity(0)
            self.add(new)
        self.play(*fades(self.current, False, UP * 0.3), *fades(new, True, UP * 0.3), run_time=rt * PACE)
        self.current = new

    def clear_stage(self, rt=0.4):
        """Fade the beat on screen out (photos included) before a beat that builds its own entrance."""
        if self.current is not None:
            self.play(*fades(self.current, False), run_time=rt * PACE)
            self.remove(self.current)
            self.current = None

    def rt(self, budget, share):
        return max(0.3, min(budget * share, 3.0)) * PACE

    # ---------------------------------------------------------------- beats
    def beat(self, b, budget):
        kind = b.get("type", "statement")
        if kind in LIVE_TYPES:
            b = {**b, "type": "live", "panels": [kind]}
            kind = "live"
        getattr(self, f"b_{kind}")(b, budget)

    # ---------------------------------------------------------------- live audio visualizers
    def _clip(self):
        sid = self.seg_now["id"]
        if DEMO_DIR is None or not (DEMO_DIR / f"{sid}.wav").exists():
            raise FileNotFoundError(f"no demo audio for {sid}")
        x, sr = rcp.read_wav(DEMO_DIR / f"{sid}.wav")
        x = x * rcp.display_gain(DEMO_DIR, sid)        # level demos: one scale for the lesson, real proportions
        return live.Clip(x if x.shape[0] > 1 else x[0], sr)

    def _marker(self, recipe, clip):
        """A moving line for the first filter's cutoff in the chain (follows its automation)."""
        for st in recipe.get("chain", []):
            if st.get("fx") in ("lowpass", "highpass", "ladder") and "cutoff" in st:
                cut = st["cutoff"]
                src_dur = float(recipe.get("source", {}).get("dur", clip.dur))
                wet0 = (src_dur + 0.4) if recipe.get("compare") == "dry_then_wet" else 0.0
                arr = rcp.ramp(cut, 400)
                return lambda t: float(arr[int(np.clip((t - wet0) / src_dur, 0, 1) * 399)])
        return None

    def b_live(self, b, budget):
        recipe = self.seg_now.get("demo", {})
        clip = self._clip()
        panels = b.get("panels", ["spectrum"])[:2]
        vertical = ORIENT == "vertical"
        n = len(panels)
        w = STAGE_W * (0.92 if vertical or n == 1 else 0.46)
        h = (STAGE_H * (0.38 if n == 2 else 0.5)) if vertical else STAGE_H * 0.58
        src = recipe.get("source", {})
        freq_hint = rcp.first(src.get("freq", 0) or src.get("carrier", 0) or 0) or None
        mobs, upds = [], []
        for i, kind in enumerate(panels):
            col = PALETTE[i % len(PALETTE)]
            if kind == "scope":
                m, u = live.scope(clip, w, h, col, MUTED, freq_hint, b.get("window_ms"))
            elif kind == "spectrum":
                m, u = live.spectrum(clip, w, h, col, MUTED, self._marker(recipe, clip) if b.get("marker", True) else None)
            elif kind == "spectrogram":
                m, u = live.spectrogram(clip, w, h, col, MUTED)
            elif kind == "waveform":
                m, u = live.waveform(clip, w, h, col, MUTED)
            elif kind == "envelope":
                env = recipe.get("envelope") or {"a": 0.01, "d": 0.1, "s": 0.8, "r": 0.2}
                m, u = live.envelope(env, float(src.get("dur", clip.dur)), w, h, col, MUTED, rcp.adsr_curve)
            elif kind == "chain":
                names = [b.get("source_label") or f"{src.get('wave', src.get('type', 'source'))}"]
                names += [st.get("label") or st.get("fx", "?") for st in recipe.get("chain", [])] + ["out"]
                m, u = live.chain(clip, names, w, h, col, MUTED, PALETTE)
            elif kind == "meter":
                m, u = live.meter(clip, w, h, col, MUTED)
            else:
                raise ValueError(f"unknown live panel {kind!r}")
            if b.get("titles") and i < len(b["titles"]):
                m = Group(m, T(b["titles"][i], 26, col).next_to(m, UP, buff=0.2))
            mobs.append(m)
            upds.append(u)
        g = Group(*mobs).arrange(DOWN if vertical else RIGHT, buff=0.7)
        fit(g, STAGE_W, STAGE_H * 0.92).move_to(C())
        g._placed = True
        self.clear_stage()
        self.play(FadeIn(g), run_time=0.5 * PACE)
        self.current = g
        self.live_update = lambda t: [u(t) for u in upds]

    def b_keep(self, b, budget):
        if self.current is not None:
            self.play(Indicate(self.current, color=ACC, scale_factor=1.04), run_time=self.rt(budget, 0.3))

    def b_statement(self, b, budget):
        g = VGroup(T(b["text"], 46, INK, BOLD))
        if b.get("sub"):
            g.add(T(b["sub"], 30, ACC))
        g.arrange(DOWN, buff=0.4)
        if LAYOUT == "whiteboard":
            g.add_to_back(SurroundingRectangle(g, color=MUTED, buff=0.4, corner_radius=0.2))
        self.swap(fit(g), self.rt(budget, 0.3))

    def b_equation(self, b, budget):
        eq = fit(MathTex(b["tex"], font_size=60, color=INK), STAGE_W * 0.95, STAGE_H * 0.5)
        g = VGroup(eq)
        if b.get("note"):
            g.add(T(b["note"], 28, ACC))
        g.arrange(DOWN, buff=0.5).move_to(C())
        g._placed = True
        self.clear_stage()
        self.play(Write(eq), run_time=self.rt(budget, 0.5))
        if len(g) > 1:
            self.play(FadeIn(g[1], shift=UP * 0.2), run_time=0.5 * PACE)
        self.current = g

    def _axes(self, b, h=None):
        xr = b.get("x", [0, 2 * np.pi])
        f = f_of(b["expr"]) if "expr" in b else None
        if "y" in b:
            yr = b["y"]
        else:
            ys = [f(x) for x in np.linspace(xr[0], xr[1], 200)] if f else [-1, 1]
            lo, hi = min(ys), max(ys)
            pad = (hi - lo) * 0.15 or 1
            yr = [lo - pad, hi + pad]
        ax = Axes(x_range=[xr[0], xr[1], (xr[1] - xr[0]) / 4], y_range=[yr[0], yr[1], (yr[1] - yr[0]) / 4],
                  x_length=STAGE_W * 0.92, y_length=h or STAGE_H * 0.42,
                  axis_config={"color": MUTED, "include_ticks": False})
        return ax, xr

    def b_plot(self, b, budget):
        ax, xr = self._axes(b)
        curve = ax.plot(f_of(b["expr"]), x_range=[xr[0], xr[1], (xr[1] - xr[0]) / 400], color=ACC, stroke_width=5)
        g = VGroup(ax)
        if b.get("label"):
            g.add(T(b["label"], 28, ACC).next_to(ax, UP, buff=0.15).align_to(ax, LEFT))
        for key, edge in (("x_label", DOWN), ("y_label", LEFT)):
            if b.get(key):
                g.add(T(b[key], 22, MUTED).next_to(ax, edge, buff=0.1))
        g.move_to(C())
        g._placed = True
        self.clear_stage()
        self.play(Create(ax), *[FadeIn(m) for m in g[1:]], run_time=0.6 * PACE)
        self.play(Create(curve), run_time=self.rt(budget, 0.55), rate_func=linear)
        g.add(curve)
        self.current = g

    def b_sum_of(self, b, budget):
        terms = b["terms"][:4]
        total = " + ".join(f"({t})" for t in terms)
        n = len(terms) + 1
        row_h = STAGE_H / n * 0.8
        rows = VGroup()
        for i, expr in enumerate([total] + terms):
            ax, xr = self._axes({"expr": expr, "x": b.get("x", [0, 2 * np.pi])}, h=row_h)
            col = INK if i == 0 else color_at(b, i - 1)
            c = ax.plot(f_of(expr), x_range=[xr[0], xr[1], (xr[1] - xr[0]) / 300], color=col, stroke_width=4)
            r = VGroup(ax, c)
            labels = b.get("labels") or []
            if i > 0 and i - 1 < len(labels):
                r.add(T(labels[i - 1], 22, col).next_to(ax, UP, buff=0).align_to(ax, LEFT))
            rows.add(r)
        rows.arrange(DOWN, buff=0.35)
        fit(rows).move_to(C())
        rows._placed = True
        self.clear_stage()
        self.play(FadeIn(rows[0]), run_time=0.6 * PACE)
        each = self.rt(budget, 0.6) / max(1, len(terms))
        for r in rows[1:]:
            self.play(TransformFromCopy(rows[0][1], r[1]), FadeIn(r[0]), *[FadeIn(m) for m in r[2:]], run_time=each)
        self.current = rows

    def b_bars(self, b, budget):
        vals = [float(v) for v in b["values"]][:8]
        labels = [str(l) for l in b["labels"]][:len(vals)]
        top = max(vals) or 1
        w = STAGE_W * 0.8 / len(vals)
        bars = VGroup()
        for i, (v, l) in enumerate(zip(vals, labels)):
            r = Rectangle(width=w * 0.7, height=max(0.05, STAGE_H * 0.5 * v / top),
                          fill_color=color_at(b, i), fill_opacity=0.9, stroke_width=0)
            val = T(f"{v:g}{b.get('unit', '')}", 24, INK)
            lab = T(l, 22, MUTED, width=w * 0.95)
            bars.add(VGroup(r, val, lab))
        for i, g in enumerate(bars):
            # bottom edge on the baseline; move_to(aligned_edge=DOWN) fails on OpenGL rectangles in Manim 0.22
            g[0].move_to(RIGHT * (i - (len(bars) - 1) / 2) * w + UP * g[0].height / 2).shift(DOWN * STAGE_H * 0.25)
            g[1].next_to(g[0], UP, buff=0.1)
            g[2].next_to(g[0], DOWN, buff=0.15)
        bars.move_to(C())
        bars._placed = True
        self.clear_stage()
        self.play(*[GrowFromPoint(g[0], g[0].get_bottom()) for g in bars], *[FadeIn(g[2]) for g in bars], run_time=self.rt(budget, 0.4))
        self.play(*[FadeIn(g[1], shift=UP * 0.1) for g in bars], run_time=0.4 * PACE)
        self.current = bars

    def b_compare(self, b, budget):
        cols = VGroup()
        width = STAGE_W * (0.46 if ORIENT == "horizontal" or LAYOUT == "split" else 0.95)
        for side, col in ((b["left"], PALETTE[0]), (b["right"], PALETTE[1])):
            card = VGroup(T(side.get("title", ""), 34, col, BOLD, width=width * 0.9),
                          T(side.get("text", ""), 26, INK, width=width * 0.9)).arrange(DOWN, buff=0.3)
            box = SurroundingRectangle(card, color=col, buff=0.3, corner_radius=0.2)
            cols.add(VGroup(box, card))
        if ORIENT == "horizontal" or LAYOUT == "split":
            cols.arrange(RIGHT, buff=0.4)
        else:
            cols.arrange(DOWN, buff=0.5)
        fit(cols).move_to(C())
        self.clear_stage()
        self.play(FadeIn(cols[0], shift=RIGHT * 0.3), run_time=self.rt(budget, 0.2))
        self.play(FadeIn(cols[1], shift=LEFT * 0.3), run_time=self.rt(budget, 0.2))
        self.current = cols

    def b_steps(self, b, budget):
        items = b["items"][:5]
        rows = VGroup()
        for i, it in enumerate(items):
            dot = Circle(radius=0.28, color=PALETTE[i % len(PALETTE)], fill_opacity=1).add(
                Text(str(i + 1), font_size=26, color=BG, weight=BOLD))
            rows.add(VGroup(dot, T(it, 32, INK, width=STAGE_W - 1.2)).arrange(RIGHT, buff=0.35))
        rows.arrange(DOWN, buff=0.45, aligned_edge=LEFT).move_to(C())
        fit(rows)
        rows._placed = True
        self.clear_stage()
        each = self.rt(budget, 0.75) / len(rows)
        for r in rows:
            self.play(FadeIn(r, shift=RIGHT * 0.3), run_time=max(0.3, each))
        self.current = rows

    def b_number(self, b, budget):
        target = float(b["value"])
        dec = 0 if target == int(target) else 1
        tracker = ValueTracker(0)
        num = always_redraw(lambda: DecimalNumber(tracker.get_value(), num_decimal_places=dec, font_size=120,
                                                  color=ACC, group_with_commas=True).move_to((C() + UP * 0.6)))
        extras = VGroup()
        if b.get("unit"):
            extras.add(T(b["unit"], 40, INK))
        if b.get("label"):
            extras.add(T(b["label"], 30, MUTED))
        extras.arrange(DOWN, buff=0.25).move_to((C() + DOWN * 1.0))
        self.clear_stage()
        self.add(num)
        self.play(tracker.animate.set_value(target), FadeIn(extras), run_time=self.rt(budget, 0.5), rate_func=smooth)
        num.clear_updaters()
        self.current = VGroup(num, extras)

    def b_timeline(self, b, budget):
        ev = b["events"][:6]
        n = len(ev)
        vertical = ORIENT == "vertical"
        length = STAGE_H * 0.85 if vertical else STAGE_W * 0.9
        line = Line(UP * length / 2, DOWN * length / 2, color=MUTED) if vertical else \
            Line(LEFT * length / 2, RIGHT * length / 2, color=MUTED)
        marks = VGroup()
        for i, e in enumerate(ev):
            frac = (i + 0.5) / n
            p = line.point_from_proportion(frac)
            d = Dot(p, color=PALETTE[i % len(PALETTE)], radius=0.11)
            at = T(e.get("at", ""), 26, PALETTE[i % len(PALETTE)], BOLD, width=2.2)
            lab = T(e.get("label", ""), 24, INK, width=STAGE_W * 0.55 if vertical else STAGE_W / n * 0.9)
            if vertical:
                at.next_to(d, LEFT, buff=0.25)
                lab.next_to(d, RIGHT, buff=0.25)
            else:
                at.next_to(d, UP, buff=0.2)
                lab.next_to(d, DOWN, buff=0.2)
            marks.add(VGroup(d, at, lab))
        g = VGroup(line, marks).move_to(C())
        fit(g)
        g._placed = True
        self.clear_stage()
        self.play(Create(line), run_time=0.5 * PACE)
        each = self.rt(budget, 0.7) / n
        for m in marks:
            self.play(FadeIn(m, scale=0.9), run_time=max(0.3, each))
        self.current = g


    # ---------------------------------------------------------------- M3: keyboard, diagram, free-form
    def b_keyboard(self, b, budget):
        """Piano keys with notes lit: intervals, chords, scales. notes: ["C4","E4","G4"]; range optional.
        Under a keyboard anchor the anchored keyboard is relit instead (same keys, new notes)."""
        if self.akb is not None:
            return self.relight(b, budget)
        group, keys, lit, labels = keyboard_mob(b)
        if b.get("label"):
            group.add(T(b["label"], 30, MUTED).next_to(keys, UP, buff=0.45))
        group = fit(group).move_to(C())
        group._placed = True
        self.clear_stage()
        self.play(FadeIn(keys, shift=UP * 0.2), run_time=0.5 * PACE)
        each = self.rt(budget, 0.5) / max(1, len(lit))
        for mk, lb in zip(lit, labels):
            self.play(GrowFromCenter(mk), FadeIn(lb, shift=UP * 0.15), run_time=max(0.25, each))
        if len(group) > 3:
            self.play(FadeIn(group[3]), run_time=0.3 * PACE)
        self.current = group

    def relight(self, b, budget):
        """A keyboard beat inside a keyboard anchor: the keys stay, the old notes go out, the new ones light up;
        the beat area shows what the notes are (the beat's label, else their names)."""
        keys0, lit0, labels0 = self.akb
        g, keys, lit, labels = keyboard_mob(b, KB_RANGE)
        g.scale(keys0.width / keys.width)
        g.shift(keys0.get_center() - keys.get_center())
        self.play(FadeOut(lit0), FadeOut(labels0), run_time=0.3 * PACE)
        self.anchor_m.remove(lit0, labels0)
        each = self.rt(budget, 0.4) / max(1, len(lit))
        for mk, lb in zip(lit, labels):
            self.play(GrowFromCenter(mk), FadeIn(lb, shift=UP * 0.1), run_time=max(0.2, each))
        self.anchor_m.add(lit, labels)
        self.akb = (keys0, lit, labels)
        text = b.get("label") or " · ".join(str(x) for x in (b.get("labels") or b.get("notes") or []))
        if text:
            self.swap(fit(T(text, 44, ACC, BOLD)), self.rt(budget, 0.2))

    # ---------------------------------------------------------------- anchor: one object kept on screen
    def enter_anchor(self):
        if self.anchor_on:
            return
        self.clear_stage(0.3)
        abox, bbox = anchor_boxes(ANCHOR.get("place"))
        set_stage(abox)
        m = self.anchor_mob(ANCHOR)
        set_stage(bbox)
        if m is None:                                  # nothing to show (an icon or photo that never arrived)
            self.anchor_on = True
            return
        for q in [m, *m.submobjects]:
            if is_img(q):
                q.set_opacity(0)
        if self.anchor_held:                           # already on screen before this clip starts
            for q in [m, *m.submobjects]:
                if is_img(q):
                    q.set_opacity(1)
            self.add(m)
            self.anchor_m, self.anchor_on = m, True
            return
        self.add(m)
        self.play(*fades(m, True), run_time=0.5 * PACE)
        self.anchor_m, self.anchor_on = m, True

    def leave_anchor(self):
        anims = fades(self.anchor_m, False) + fades(self.current, False)
        if anims:
            self.play(*anims, run_time=0.4 * PACE)
        for m in (self.anchor_m, self.current):
            if m is not None:
                self.remove(m)
        self.anchor_m, self.akb, self.current, self.anchor_on = None, None, None, False
        set_stage(FULL_STAGE)

    def anchor_mob(self, a):
        """The anchored object, fitted to the anchor's box (the stage area is set to that box while building)."""
        if a["type"] == "keyboard":
            g, keys, lit, labels = keyboard_mob(a, KB_RANGE)
            self.akb = (keys, lit, labels)
            return fit(g).move_to(C())
        if a["type"] == "icon":
            m = icon_img(a.get("name"), STAGE_H * 0.8)
            if m is None:
                return None
            g = Group(m)
            if a.get("label"):
                g.add(T(a["label"], 28, MUTED))
            return fit(g.arrange(DOWN, buff=0.2)).move_to(C())
        if a["type"] == "image":
            return self.photo_group(a, STAGE_W, STAGE_H)
        return None

    # ---------------------------------------------------------------- pictures of real things
    def pop_in(self, m, rt):
        """An image (icon) grows in with a small overshoot; plain Transforms crash on OpenGL images."""
        w0 = m.width
        m.set_opacity(0)
        self.add(m)
        self.play(UpdateFromAlphaFunc(m, lambda x, a: x.set_opacity(min(1.0, max(0.0, a) * 1.5))
                                      .scale_to_fit_width(w0 * max(0.05, 0.5 + 0.5 * a))),
                  run_time=rt, rate_func=rate_functions.ease_out_back)

    def b_icon(self, b, budget):
        m = icon_img(b.get("name"), min(STAGE_H * 0.5, STAGE_W * 0.7))
        if m is None:
            return self.b_statement({"text": b.get("label") or short_text(self.seg_now), "sub": b.get("sub")}, budget)
        texts = VGroup()
        if b.get("label"):
            texts.add(T(b["label"], 42, INK, BOLD))
        if b.get("sub"):
            texts.add(T(b["sub"], 28, ACC))
        texts.arrange(DOWN, buff=0.2)
        g = Group(m, texts).arrange(DOWN, buff=0.4) if len(texts) else Group(m)
        fit(g).move_to(C())
        self.clear_stage()
        self.pop_in(m, self.rt(budget, 0.3))
        if len(texts):
            self.play(FadeIn(texts, shift=UP * 0.15), run_time=0.4 * PACE)
        self.current = g

    def b_icons(self, b, budget):
        names = list(b.get("names") or [])[:4]
        labels = list(b.get("labels") or [])
        cols, imgs = [], []
        size = min(STAGE_W / max(2, len(names)) * 0.62, STAGE_H * 0.32)
        for i, n in enumerate(names):
            lab = str(labels[i]) if i < len(labels) and labels[i] else ""
            m = icon_img(n, size)
            if m is None and not lab:
                continue
            col = Group(m if m is not None else T(lab, 34, INK, BOLD))
            if m is not None and lab:
                col.add(T(lab, 26, INK, width=STAGE_W / max(2, len(names)) * 0.95))
            col.arrange(DOWN, buff=0.25)
            cols.append(col)
            imgs.append(m)
        if not cols:
            return self.b_statement({"text": short_text(self.seg_now)}, budget)
        row = Group(*cols).arrange(RIGHT, buff=0.55, aligned_edge=UP)
        arrows = VGroup()
        if b.get("connect"):
            for a_, b_ in zip(cols, cols[1:]):
                arrows.add(Arrow(a_[0].get_right(), b_[0].get_left(), buff=0.12, color=MUTED, stroke_width=5,
                                 max_tip_length_to_length_ratio=0.4))
        g = Group(row, arrows) if len(arrows) else Group(row)
        fit(g).move_to(C())
        if len(arrows):                                # fit() moved the row: rebuild the arrows at the new positions
            g.remove(arrows)
            arrows = VGroup(*[Arrow(a_[0].get_right(), b_[0].get_left(), buff=0.12, color=MUTED, stroke_width=5,
                                    max_tip_length_to_length_ratio=0.4) for a_, b_ in zip(cols, cols[1:])])
            g.add(arrows)
        self.clear_stage()
        each = self.rt(budget, 0.7) / len(cols)
        for i, (col, m) in enumerate(zip(cols, imgs)):
            if i and len(arrows):
                self.play(GrowArrow(arrows[i - 1]), run_time=0.25 * PACE)
            if m is not None:
                self.pop_in(m, max(0.3, each * 0.7))
                rest = [q for q in col.submobjects if q is not m]
                if rest:
                    self.play(*[FadeIn(q, shift=UP * 0.1) for q in rest], run_time=max(0.2, each * 0.3))
            else:
                self.play(FadeIn(col), run_time=max(0.3, each))
        self.current = g

    def photo_group(self, b, w, h):
        if b.get("type") == "illustration":                         # drawn by engines/comfy_images.py
            from engines.comfy_images import clean
            info = ASSETS.get("illustrations", {}).get(clean(b.get("prompt")))
        else:
            info = ASSETS.get("images", {}).get(b.get("query"))
        if not info or not Path(info["path"]).exists():
            return None
        img = Img(info["path"])
        img.scale_to_fit_width(w)
        if img.height > h * 0.8:
            img.scale_to_fit_height(h * 0.8)
        g = Group(img)
        if info.get("credit"):
            word = "Photo" if SCRIPT.get("language", "en") == "en" else "Foto"
            g.add(T(f"{word}: {info['credit']}", 18, MUTED, width=w))
        return g.arrange(DOWN, buff=0.12).move_to(C())

    def b_image(self, b, budget):
        lab = T(b["label"], 36, INK, BOLD) if b.get("label") else None
        g = self.photo_group(b, STAGE_W, min(STAGE_H, room()) - (lab.height + 0.3 if lab else 0))
        if g is None:
            if b.get("icon"):
                return self.b_icon({"name": b["icon"], "label": b.get("label")}, budget)
            note_fallback(self.seg_now["id"], b.get("type"), "no picture found for "
                          + repr(str(b.get("query") or b.get("prompt") or "")[:80]))
            return self.b_statement({"text": b.get("label") or short_text(self.seg_now)}, budget)
        if lab is not None:
            g = Group(lab, *g.submobjects).arrange(DOWN, buff=0.25).move_to(C())
        img = next(q for q in g.submobjects if is_img(q))
        self.clear_stage()
        img.set_opacity(0)
        self.add(g)
        others = [q for q in g.submobjects if q is not img]
        self.play(UpdateFromAlphaFunc(img, lambda x, a: x.set_opacity(a)), *[FadeIn(q) for q in others],
                  run_time=0.6 * PACE)
        self.current = g
        hold = self.seg_t0 + DUR[self.seg_now["id"]] - self.renderer.time - 0.1
        if hold > 0.5:                                 # slow push-in for the rest of the line
            w0 = img.width
            self.play(UpdateFromAlphaFunc(img, lambda x, a: x.scale_to_fit_width(w0 * (1 + 0.05 * a))),
                      run_time=hold, rate_func=linear)

    def b_illustration(self, b, budget):
        """A picture of an idea from the local image model; without one, the icon or the label (b_image)."""
        self.b_image(b, budget)

    def overlay_slot(self, kind, w, h, label=None) -> bool:
        """Leave a box empty for a clip the visuals stage lays over the render (overlays.py) and note where and
        when. False when no clip was prepared for this segment (the beat then falls back to Manim)."""
        sid = self.seg_now["id"]
        if sid not in ASSETS.get("overlays", {}):
            return False
        self.clear_stage()
        lab = T(label, 34, INK, BOLD) if label else None
        aspect = w / h
        h = min(h, room() - (lab.height + 0.3 if lab else 0))
        w = min(w, h * aspect)                         # keep the clip's shape when the captions leave less room
        centre = C() + (UP * (lab.height + 0.3) / 2 if lab else 0)
        if kind in ("scene", "assembly") and self.fills_frame() and lab is None:
            w, h, centre = config.frame_width, config.frame_height, ORIGIN
        x0, y0 = centre[0] - w / 2, centre[1] + h / 2
        px = config.pixel_width / config.frame_width
        cold = COLD_OPEN and self.seg_t0 == 0 and sid == SEGS[0]["id"]        # there at frame 0, no fade in
        self.overlays.append({"sid": sid, "kind": kind, "t0": 0.0 if cold else round(self.renderer.time, 3), "cold": cold,
                              "t1": round(self.seg_t0 + DUR[sid], 3),
                              "x": round((x0 + config.frame_width / 2) * px), "y": round((config.frame_height / 2 - y0) * px),
                              "w": round(w * px), "h": round(h * px)})
        if lab is not None:
            lab.move_to(centre + DOWN * (h / 2 + 0.15 + lab.height / 2))
            self.play(FadeIn(lab, shift=UP * 0.1), run_time=0.4 * PACE)
            self.current = lab
        return True

    def clip_box(self, w0, h0, share) -> tuple[float, float]:
        """Box for this segment's Blender clip in the clip's own shape: a wide clip takes the whole stage."""
        clip = ASSETS.get("overlays", {}).get(self.seg_now["id"]) or {}
        aspect = (clip.get("w") or w0) / (clip.get("h") or h0)
        w = min(STAGE_W * (1.0 if aspect > 1.2 else 0.95), STAGE_H * (1.0 if aspect > 1.2 else share) * aspect)
        return w, w / aspect

    def fills_frame(self) -> bool:
        """A clip in the shape of the frame (16:9, or 9:16 in a vertical video) takes all of it, title, source line and
        captions included: the scene leaves them room."""
        clip = ASSETS.get("overlays", {}).get(self.seg_now["id"]) or {}
        aspect = (clip.get("w") or 1) / (clip.get("h") or 1)
        return aspect < 0.6 if ORIENT == "vertical" else FLOOR is None and aspect > 1.2

    def b_object(self, b, budget):
        side = min(STAGE_W * 0.9, STAGE_H * 0.78)
        if self.overlay_slot("object", side, side, b.get("label")):
            return
        if b.get("icon"):
            return self.b_icon({"name": b["icon"], "label": b.get("label")}, budget)
        self.b_statement({"text": b.get("label") or short_text(self.seg_now)}, budget)

    def b_scene(self, b, budget):
        """A Blender scene (engines/blender_spec.py) laid over a square box. Without Blender or a render: the
        scene's icons in a row, else its label or first text as a statement."""
        if self.overlay_slot("scene", *self.clip_box(960, 960, 0.8), b.get("label")):
            return
        items = [i for i in b.get("items") or [] if isinstance(i, dict)]
        names = [i["name"] for i in items if i.get("kind") == "icon" and i.get("name")][:4]
        if len(names) >= 2:
            return self.b_icons({"names": names, "labels": [""] * len(names)}, budget)
        if len(names) == 1:
            return self.b_icon({"name": names[0], "label": b.get("label")}, budget)
        text = b.get("label") or next((i.get("text") for i in items if i.get("kind") == "text"), None)
        self.b_statement({"text": text or short_text(self.seg_now)}, budget)

    def b_assembly(self, b, budget):
        """A 3D assembly (engines/assembly_spec.py, toon parts that drop in and snap together) over a tall box.
        Without Blender or a render: its caption words as a statement, else the label."""
        if self.overlay_slot("assembly", *self.clip_box(864, 1152, 0.82), b.get("label")):
            return
        words = [str(c.get("text")) for c in b.get("captions") or [] if isinstance(c, dict) and c.get("text")]
        self.b_statement({"text": b.get("label") or " · ".join(words[:3]) or short_text(self.seg_now)}, budget)

    def b_score(self, b, budget):
        """Sheet music engraved by MuseScore (engines/notation.py), laid over a wide box. Without MuseScore or a
        render: the same notes lit on the keyboard."""
        clip = ASSETS.get("overlays", {}).get(self.seg_now["id"]) or {}
        w = STAGE_W * 0.95
        h = min(STAGE_H * 0.6, w * clip.get("h", 1) / max(1, clip.get("w", 3)))
        if self.overlay_slot("score", w, h, b.get("label")):
            return
        from engines import notation
        try:
            notes = notation.keyboard_notes(b)
        except ValueError:
            notes = []
        if notes:
            return self.b_keyboard({"notes": notes, "label": b.get("label")}, budget)
        self.b_statement({"text": b.get("label") or short_text(self.seg_now)}, budget)

    def b_title(self, b, budget):
        w = STAGE_W * 0.98
        if self.overlay_slot("title", w, w * 0.64):
            return
        self.b_statement({"text": b["text"]}, budget)

    def b_diagram(self, b, budget):
        """Boxes joined by arrows, revealed in order: signal chains, processes. nodes: ["Mic","EQ","Compressor"]."""
        nodes = [str(n) for n in b["nodes"][:6]]
        longest = max(len(n) for n in nodes)
        flow = b.get("direction") or ("down" if ORIENT == "vertical" and (len(nodes) > 3 or longest > 7) else
                                      "down" if len(nodes) * max(longest, 6) > 60 else "right")
        hi = b.get("highlight")
        box_w = STAGE_W * (0.8 if flow == "down" else min(0.3, 0.95 / len(nodes)))
        boxes = VGroup()
        for i, n in enumerate(nodes):
            col = ACC if (hi is not None and i == hi) else INK
            t = T(n, 30 if flow == "down" else 26, col, BOLD, width=box_w - 0.4)
            r = RoundedRectangle(corner_radius=0.18, width=box_w, height=max(1.0, t.height + 0.55),
                                 stroke_color=col, stroke_width=4, fill_color="#1C2638", fill_opacity=1)
            boxes.add(VGroup(r, t.move_to(r)))
        boxes.arrange(DOWN if flow == "down" else RIGHT, buff=0.75)
        arrows = VGroup(*[Arrow(boxes[i].get_bottom() if flow == "down" else boxes[i].get_right(),
                                boxes[i + 1].get_top() if flow == "down" else boxes[i + 1].get_left(),
                                buff=0.08, color=MUTED, stroke_width=5, max_tip_length_to_length_ratio=0.35)
                          for i in range(len(boxes) - 1)])
        group = fit(VGroup(boxes, arrows)).move_to(C())
        group._placed = True
        self.clear_stage()
        each = self.rt(budget, 0.7) / max(1, len(boxes))
        for i, bx in enumerate(boxes):
            anims = [FadeIn(bx, scale=0.95)]
            if i > 0:
                anims.insert(0, GrowArrow(arrows[i - 1]))
            self.play(*anims, run_time=max(0.3, each))
        self.current = group

    def b_manim(self, b, budget):
        import freeform
        m = fit(freeform.build(b["code"], globals()))
        self.swap(m.move_to(C()), self.rt(budget, 0.3))

NAMED = {"blue": "#6AA9FF", "red": "#FF6B6B", "green": "#4FD1A5", "yellow": "#FFD23F", "amber": "#FF9F1C",
         "orange": "#FF9F1C", "purple": "#B497FF", "white": INK, "grey": MUTED, "gray": MUTED}


def color_at(b, i):
    """Beat colour i: an explicit `colors` entry (name or #hex) wins, else the lesson palette."""
    cols = b.get("colors") or []
    if i < len(cols):
        c = str(cols[i])
        return c if c.startswith("#") else NAMED.get(c.lower(), PALETTE[i % len(PALETTE)])
    return PALETTE[i % len(PALETTE)]


def notes_of(b) -> list[int]:
    return [rcp.note_to_midi(n) if isinstance(n, str) else int(n) for n in b.get("notes", [])]


def kb_range(beats_) -> tuple[int, int]:
    """Whole octaves covering every note of these keyboard beats (the anchor and the beats it relights)."""
    ns = [n for b in beats_ for n in notes_of(b)]
    return (12 * (min(ns) // 12), 12 * (max(ns) // 12) + 11) if ns else (60, 71)


KB_RANGE = kb_range(([ANCHOR] if ANCHOR and ANCHOR.get("type") == "keyboard" else []) +
                    [s["visual"] for s in SEGS if s.get("id") in ANCHOR_IDS and (s.get("visual") or {}).get("type") == "keyboard"])


def keyboard_mob(b, rng=None):
    """(group, keys, lit, labels): piano keys with the beat's notes lit and named underneath. rng fixes the keys
    (lowest, highest MIDI note) so an anchored keyboard keeps the same keys while its notes change."""
    notes = notes_of(b)
    if rng:
        lo, hi = rng
    elif b.get("range"):
        lo, hi = [rcp.note_to_midi(n) for n in b["range"]]
    else:
        lo, hi = kb_range([b])
    whites = [m for m in range(lo, hi + 1) if m % 12 in (0, 2, 4, 5, 7, 9, 11)]
    ww = min(0.95, STAGE_W * 0.92 / max(7, len(whites)))
    keys, lit, labels = VGroup(), VGroup(), VGroup()
    pos = {}
    for i, m in enumerate(whites):
        k = Rectangle(width=ww, height=ww * 4.6, stroke_color=BG, stroke_width=2, fill_color=INK, fill_opacity=1)
        k.move_to(RIGHT * (i * ww))
        keys.add(k)
        pos[m] = k
    for m in range(lo, hi + 1):
        if m % 12 in (1, 3, 6, 8, 10) and m - 1 in pos:
            k = Rectangle(width=ww * 0.6, height=ww * 2.9, stroke_width=0, fill_color="#1C2638", fill_opacity=1)
            z(k.move_to(pos[m - 1].get_top() + RIGHT * ww / 2 + DOWN * ww * 1.45), 2)
            keys.add(k)
            pos[m] = k
    names = b.get("labels") or [None] * len(notes)
    for j, m in enumerate(notes):
        if m not in pos:
            continue
        k = pos[m]
        col = color_at(b, j)
        mark = Circle(radius=ww * 0.22, color=col, fill_opacity=1, stroke_width=0)
        z(mark.move_to(k.get_bottom() + UP * ww * (0.55 if m % 12 in (0, 2, 4, 5, 7, 9, 11) else 0.5)), 3)
        lit.add(mark)
        txt = names[j] if j < len(names) and names[j] else rcp.midi_to_name(m)
        labels.add(Text(str(txt), font_size=24, color=col, weight=BOLD).next_to(k, DOWN, buff=0.2))
    return VGroup(keys, lit, labels), keys, lit, labels


def set_stage(box):
    """Beats lay out inside this box (width, height, centre x, centre y) until it is set again."""
    global STAGE_W, STAGE_H, STAGE_X, STAGE_Y
    STAGE_W, STAGE_H, STAGE_X, STAGE_Y = box


def anchor_boxes(place=None):
    """(anchor box, beat box): see beats.split_stage."""
    return split_stage(place, FULL_STAGE, ORIENT == "vertical")


def icon_img(name, height):
    """The icon as an image (visuals/raster_icons.py made the PNG), or None when it was not fetched."""
    info = ASSETS.get("icons", {}).get(name or "")
    if not info or not info.get("png") or not Path(info["png"]).exists():
        return None
    m = Img(info["png"])
    m.scale_to_fit_height(max(0.3, height))
    return m


def title_text_fallback(seg):
    """A few words of the line, never the lesson title: what a broken beat shows instead."""
    return short_text(seg) or seg.get("narration", "")[:60]
