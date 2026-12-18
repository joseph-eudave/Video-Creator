# Step card: fact list gate

**Goal:** every number, year and named fact the video says or shows comes from a source someone can open,
with the exact words that state it.

**Input:** the lesson script (`topics/<topic>/lessons/<id>/script.<lang>.json`).
**Output:** `lessons/<id>/factlist.json`, and `lessons/<id>/sources.<lang>.md` for the description and archive.

Tools: MCP `facts_draft`, `facts_check` (server `vc-review`), or `vc facts <lesson> --draft` and `vc facts <lesson>`.

## Steps (in order)

1. **Draft.** `vc facts <lesson> --draft` writes `factlist.json` with one empty entry per number the gate
   will ask about (it never overwrites an existing file; edit that one instead).
2. **Source each fact.** For every entry fill `claim`, `value`, `unit`, `source.title`, `source.publisher`,
   `source.url`, `quote` (copied exactly from the page you opened) and `read_on` (today, YYYY-MM-DD).
   Prefer, in order: standards bodies and official data (ISO, NIST, AES, ITU, central banks), textbooks and
   encyclopaedias (Britannica), manufacturer data sheets, peer-reviewed papers. Not forums, not AI answers.
3. **Same quote, other numbers.** A condition or a rounded form the same quote supports goes in `also`
   (343 m/s "at 20 °C" → `"also": [20]`).
4. **Names.** A person, place or product name that matters gets `"kind": "name"`; add common misspellings
   to `wrong_spellings` so the gate catches them.
5. **Check.** `vc facts <lesson>` (or `facts_check`). Fix every error:
   - "... is not in the fact list" → source it, or change the script if no source says it.
   - "the value N is not in its quote" → wrong value or wrong quote; open the page again.
   - "needs source.url / a quote / read_on" → fill it.
   - "name 'X' should be spelled 'Y'" → fix the spelling in the script.
6. **Build.** The build runs the gate again at QA (`review.facts_gate`: `warn` lists problems, `block` makes
   them errors so `vc check` fails and QA marks the video not ok, `off` skips). QA never deletes the video.

## Rules
- **Never invent a source, a URL or a quote.** If you cannot open the page, the fact is not sourced.
- If sources disagree, use the most authoritative and say "about" in the script.
- A number you computed (a wavelength from a frequency) is a maths check, not a fact: the gate accepts it
  when `brain/facts.py` can recompute it; add `"derived": "how"` if you list it.
- Change the script to match the source, never the source to match the script.
