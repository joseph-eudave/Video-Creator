# Image direction — professional, energetic, familiar

2026-12-06 · research proposal for the brand kit (to be confirmed by the owner). Nothing here is final: it gives the pipeline a coherent default until the brand is set.

## The idea in one line

**"A calm, expert desk with one bright light on it."** A deep, steady base signals competence and trust; one warm accent carries the energy and points at what matters; recurring, predictable elements make every video feel like a familiar place.

## Principles (and why)

| Principle | In practice | Grounding |
|---|---|---|
| **Coherence** | Nothing on screen that does not teach. No decorative particles, stock textures or background loops. | Mayer's coherence principle: people learn better when extraneous words, pictures and sounds are excluded. |
| **Signalling** | The accent colour marks the one thing to look at *now*: the term being named, the spike that matters. Used sparingly, it stays powerful. | Signalling principle: cues that highlight essential information help learning. |
| **One meaning per colour** | Each concept keeps its colour for the whole lesson (and across a topic): the signal is always blue, components always their own colours. | Consistent colour coding is standard guidance for readable educational text. |
| **Phone first** | Designed for a small screen, bright light, sound off: big type, high contrast, generous margins, captions always on. | An analysis of educational video frames found 86–98 % with fonts too small for mobile. |
| **Familiar rhythm** | Same narrator, same opening move (hook line + title on screen in under a second), same end beat, same caption style, every time. | Familiarity comes from repetition of a few recognisable elements, not from mascots. |
| **Energy from pace, not noise** | Energy comes from a visual change on each narration beat and confident motion, not loud music, shakes or flashes. | Keeps it professional; no sensory overload (also kinder to viewers with photosensitivity). |

## Palette (proposal)

| Role | Colour | Hex | Why |
|---|---|---|---|
| Background | Deep ink navy | `#0F1726` | Blue reads as trustworthy and competent; near-black navy is calmer than pure black and keeps contrast high. |
| Surface / panels | Slate | `#1C2638` | Separates panels without boxes. |
| Text | Warm off-white | `#F4F1EA` | Softer than pure white; 15.9:1 on the background (WCAG AA needs 4.5:1). |
| Secondary text | Cool grey | `#A9B2C3` | Labels, axes. |
| **Accent (energy)** | Amber orange | `#FF9F1C` | Orange carries energy and friendliness; one accent only. |
| Data 1 | Sky blue | `#5AA9FF` | Primary signal / main object. |
| Data 2 | Mint | `#3DD6A3` | Second component / "correct". |
| Data 3 | Coral | `#FF6B7A` | Third component / "careful". |

**Checked 2026-12-06:** every colour is ≥ 6.5:1 against the background (coral is the lowest). Simulated colour blindness keeps the data colours apart, but mint vs coral is the weakest pair (ΔE ≈ 18 for deuteranopia, ≈ 26 for protanopia, against ≈ 110 for normal vision), so those two never carry meaning by colour alone: they always get a label or a different shape.

## Typography (all OFL, so licence-clean)

| Use | Font | Notes |
|---|---|---|
| Titles, labels | **Inter** (Semibold / Bold) | Neutral, modern, professional; excellent at small sizes. |
| Captions | **Atkinson Hyperlegible** | Designed for legibility, distinct letterforms; strong for captions on phones. |
| Maths | Computer Modern via LaTeX (Manim default) | Reads as "real maths"; consistent with textbooks. |
| Code | JetBrains Mono | Only when code appears. |

Sizes for 1080 × 1920: titles ≥ 64 px, labels ≥ 40 px, captions ≥ 52 px in a 70 % black box; 1080 × 1920 safe area: keep text out of the top 8 % and the bottom 25 % (platform UI).

## Motion

- Ease-in-out, 0.3–0.6 s for most transitions; nothing faster than 0.2 s, no strobe or flash.
- One visual change per narration beat; animate *into* the meaning (draw the wave, split it, collapse it), not around it.
- Recurring moves: a 0.5 s title reveal, an accent underline when a key term is named, a 0.8 s hold on the final frame.

## Sound identity

- The narrator (Drama 3 anchor voice) **is** the brand: the same voice across all videos and languages.
- Music beds: light, low, instrumental, ducked under the voice; the same 2–3 bed styles per series.
- A short (< 1 s) audio logo at the end, made once in FL Studio, the same on every video.

## What the owner decides later

Name, logo and wordmark; final accent colour; intro/outro; watermark; whether a presenter or avatar ever appears.

## Sources

- Mayer, coherence and signalling principles — https://cambridge.org/core/books/cambridge-handbook-of-multimedia-learning/principles-for-reducing-extraneous-processing-in-multimedia-learning/F29A19FCD34C542806F736E0661C05F5
- Mobile video legibility (font size, text density) — https://kixlab.github.io/website-files/2021/chi2021-lbw-MobileGuideline-paper.pdf
- Colour associations (blue: competence and trust; orange: energy) — https://vistaprint.com/hub/color-psychology
- Accessible course video guidance — https://learning.nd.edu/resource-library/designing-accessible-course-videos/
