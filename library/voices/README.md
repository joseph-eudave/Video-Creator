# Channel narrators

One native narrator per language: `<lang>/anchor.wav` + `<lang>/anchor.txt` (its exact transcript).
Every line in that language is cloned from it, so all lessons share one voice. Never clone across
languages: the accent carries over.

- Missing anchor: the first build generates one natively (Drama 3, seed 123) and saves it here.
- To choose one: `vc.bat narrator --lang es --candidates 5`, listen in `es/candidates/`, then
  `vc.bat narrator --lang es --pick <n>`. Changing an anchor regenerates that language's lines.

Named narrators (a recorded voice, e.g. the owner's): `<lang>/<name>.wav` + `<name>.txt`, chosen with
`vc.bat narrator --lang es --use <name>`. They stay out of git. See `pipeline/core/NARRATOR_GUIDE.md`.

Generated with Fish Audio Drama 3 (Community License, opted in). Ours to use commercially under its terms.
