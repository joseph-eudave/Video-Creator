# House rules for looks

Source: the "banned defaults" idea and list from Charlie Hills' motion-graphics-skills (MIT licence), adapted
to our scene types. These are the looks that make AI-made explainers look like templates.

## Banned (errors)
| id | Look | Use instead |
|---|---|---|
| typewriter | text typed letter by letter | show the whole label, or reveal it word by word on the spoken word |
| glow | glow, neon, outer shadow halos | a solid accent colour on the key word |
| bounce | bouncy or elastic easing | ease in-out; motion that stops cleanly |
| text_gradient | gradient colours inside text | one text colour, accent on one word |
| gradient_background | gradient backgrounds | flat background from the brand kit |
| fade_everything | every element just fading in | move, draw or grow each element in a way that shows what it is |
| emoji | emoji on screen | an icon from the icon set, or nothing |

## Rhythm (warnings)
| Rule | Value |
|---|---|
| something new appears every | 2–4 s |
| same picture type in a row, at most | 2 |
| one still beat, at most | 8 s |
| display fonts | 1 |
| colours in scene code | 3 |
| first change | within 3 s (hook) |

The values live in `visuals/house_rules.py` (`BANNED`, `RHYTHM`) so the check, the prompt and this page agree.

## What is checked
Style fields (`anim`, `style`, `easing`, `background`, `font` and similar, see `STYLE_KEYS`) and Manim code.
Never the words a label says.

## Changing a rule
Edit `BANNED` or `RHYTHM`, update this table, add a test. A per-topic style guide may allow more (for example
a retro topic wanting a typewriter); add an explicit allow list for that topic rather than removing the rule.
