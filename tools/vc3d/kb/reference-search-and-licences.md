# Finding references, and which pictures you may use

## Facts (sizes)
1. Maker's datasheet or user guide (PDF). Best: numbers with units, often a dimension drawing.
2. Maker's product page.
3. A big retailer's copy of the datasheet (fine; cite where you read it).
4. Encyclopedia pages for context (what the parts are called, how it works).
Write down the exact words next to the number (`quote`). If the sheet does not say which
number is which (e.g. "51 mm, 162 mm, 23 mm"), say so in `note` and settle it with a photo.
Record `read_on` (YYYY-MM-DD): specs change.

When one product does not give every size, a second product of the same class may fill
the gap. Say so in `archetype`, and the model is "generic", not either product.

## Pictures
- Look on Wikimedia Commons first: each file page shows author and licence.
- Allowed to keep in a video (`use: kept`): public domain, CC0, CC BY, CC BY-SA (credit the
  author; CC BY-SA also needs share-alike). Everything else: `use: modelling_only`.
- A modelling-only picture is a guide for shapes and proportions; it is never shown.
- Record: page URL, author, licence, what the view is, sha256 of the saved file.
- If the computer cannot download a file, a browser screenshot of the image itself is
  fine; say so in `captured`.
- Never take sizes from a photo of a different size of product (a 12-inch driver for a
  6.5-inch one): use it for how parts look, and write that in its `note`.

## Brands
Model a generic object: no logos, model names, stickers or printed text, even if the
photo shows them. Say so in `brand_policy`.
