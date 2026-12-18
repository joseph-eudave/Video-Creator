# Measuring a reference photo

Works for side views of round objects (mics, bottles, knobs, drivers seen from the side).

1. Crop the photo to the object on a plain light background, object upright.
2. `measure_image(name, file, height_mm=<stated overall length>, z_mm=[...])` finds the
   outline (pixels darker than `threshold`), scales it so the object's height equals the
   stated size, and returns the width at each height.
3. Shiny or white parts (a chrome grille) can blend with the background: raise
   `threshold` (e.g. 240) for that part and check the width against a stated diameter.
4. Each width you use becomes a fact `kind: measured_from_image`, `source: <image id>`,
   `method: <the method string the tool returns>`, confidence `medium`, with a `width_at`
   check over a small height band.
5. Lens perspective: a phone photo taken close up makes the near end look bigger. Prefer
   photos taken from far away (product shots), and check one measured width against a
   stated one (e.g. photo tail 22.8 mm vs stated 23 mm).
6. The verify step renders the model's outline in the same view and compares it row by
   row: mean difference at most 1 mm passes. The overlay shows orange where only the photo
   is and blue where only the model is.
