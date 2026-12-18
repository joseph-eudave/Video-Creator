# Step card: reference-grounded 3D model

**Goal:** a 3D model of a real kind of object whose every size comes from a cited source,
checked against photos, with labelled parts that can be pulled apart in a video.

**Input:** the object in plain words (e.g. "a 6.5-inch woofer"), and the video's need
(hero shot, exploded view, cutaway).
**Output:** `examples/<name>/` with `refsheet.json` + `refsheet.md` (the truth),
`model.py`, `out/verify/report.md` (PASS), comparison pictures, labelled renders, GLB/USDA.

Tools: the `vc3d` MCP server (`get_step_card`, `get_kb`, `new_object`, `read_file`,
`write_file`, `validate_refsheet`, `measure_image`, `build`, `verify`, `render_view`,
`export`, `run_all`), or the same commands through `python -I run.py <command>`.

## Steps (do them in order; do not skip a check)

1. **Start.** `new_object(name)` with a lower_snake_case name. Pick ONE archetype: the
   best-documented real product of that kind. The model stays generic (no logos, no text).
2. **Find the facts.** Search for the maker's datasheet first, then the maker's page,
   then an encyclopedia. For each size write a fact with `kind: stated`, the source id,
   the words from the source in `quote` (or `paraphrase: ...`) and `read_on` (today).
   Aim for: overall size, the main diameters, the part sizes that a lesson talks about.
   See `get_kb("reference-search-and-licences")`.
3. **Find the pictures.** At least one photo from an angle you can match (side view is
   best), plus a cross-section or diagram if the object has insides. Prefer public
   domain / CC0 / CC BY / CC BY-SA (Wikimedia Commons is the first place to look).
   Save them in `refs/`, record page URL, author, licence, sha256. Pictures guide the
   model only; they are never shown in a video unless `use: kept` and the licence allows.
4. **Measure the photo** (if it is a side view): `measure_image(name, file, height_mm, z_mm)`
   with `height_mm` = a stated size of the whole object. Each width you use becomes a fact
   `kind: measured_from_image` with the image id and the method string the tool returns.
   See `get_kb("measuring-photos")`.
5. **Fill the gaps honestly.** Any size with no source goes in `estimates` with a `why`.
   A size worked out from facts is `kind: derived` with its `method`.
6. **Add checks.** Every stated size the model shows gets a `check`
   (`extent`, `width`, `width_at`, with `of` = a part or a list of parts). Name the
   parts and list what drives each one.
7. **Validate.** `validate_refsheet(name)` must return no problems.
8. **Write `model.py`.** Read each size with `D.fact(id)` or `D.est(id)` (never a bare
   number, apart from `COSMETIC` bevels and film thicknesses). Each part is a
   `s3d.group` named as in the sheet; every part except the base gets a prismatic
   `explode_<part>` joint. Fill `LABELS`, `EXPLODE`, `VIEWS` (a view with
   `match_image` for the measured photo; `compare_image` for photos you match by eye).
   Read `get_kb("sand3d-gotchas")` first.
9. **Verify.** `verify(name)`. Read `out/verify/report.md` and look at every
   `compare_*.png`. Fix the model (not the facts) until it says **PASS**:
   all size checks inside tolerance, no missing parts or joints, photo outline mean
   difference at most 1 mm (or the view's `silhouette_tolerance_mm`).
10. **Finish.** `run_all(name)`: labelled hero, exploded and cutaway renders, GLB with
    joints, USDA, exploded GLB. Look at each picture before you hand it over.
11. **Teardown clip (when the lesson needs one).** Add `TEARDOWN` to `model.py`
    (see GUIDE.md), run `teardown(name, test=True)`, look at `sheet.png` (every part in
    frame, labels on their parts, nothing under the title or the sound wave), then
    `teardown(name, test=False)`. Keep the on-screen note that movement is enlarged and slowed.

## Rules
- A number with no source is an estimate and is listed as one. Never present an estimate as a fact in a script.
- Facts that disagree: keep both, note the conflict in `note`, pick one and say why.
- One fact per id; never edit a fact to make a check pass.
- No brand logos, model names or printed text on the model.
- Keep every reference image's licence and author; do not use an image whose licence you cannot find.

## Done when
`report.md` says PASS, the comparison pictures look right to a person, and the labelled
renders have every label on its part and none cut off.
