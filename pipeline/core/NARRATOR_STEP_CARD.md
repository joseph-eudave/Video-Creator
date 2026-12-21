# Step card: use a recorded voice as the narrator

**Goal:** every video in one language read in a recorded person's voice, cloned by Drama 3.

**Input:** a WAV of 15-25 s, one speaker, in that language, and that person's consent.
**Output:** `library/voices/<lang>/<name>.wav` + `<name>.txt`, chosen in `engines.voice.narrator.<lang>`.

Tools: `vc narrator`, `vc build <topic> --stage voice`. Guide: `NARRATOR_GUIDE.md`.

## Steps (in order)

1. **Put the take in place.** Copy it to `library/voices/<lang>/takes/`. Never upload it anywhere.
2. **Import it.** `vc narrator --lang <lang> --import library\voices\<lang>\takes\<file>.wav --name <name>`.
   An older take of that name moves to `old/` by itself.
3. **Read the transcript.** The command prints it. It must match the take word for word. Write numbers and
   names as spoken. Fix `<name>.txt` by hand if needed.
4. **Read the warnings.** Under 10 s or over 30 s: cut a better 20-25 s part and import again.
5. **Try 3 lines.** Build the voice stage of one short lesson with the new narrator, or run
   `pipeline/engines/drama3_voice.ps1` on a 3-line script with `-Anchor` set to the new take.
6. **Check the words.** The voice check (faster-whisper) must hear every line right.
7. **Make the samples.** `vc narrator --samples` (or the GUI button). The owner plays the 10 s Spanish and English
   sample of every voice in GUI Settings. Use the new narrator only after a yes.
8. **Choose it.** `vc narrator --lang <lang> --use <name>` (another language's voice: `--use es/joseph`), or GUI Settings. `vc narrator --lang <lang> --list`
   shows `*` next to the one in use.
9. **Build.** The next build voices that language again.

## Rules
- Never overwrite or delete a take in `library/voices/`: replacing goes through `--import`, which sets the old one
  aside.
- Never commit, upload or attach a named narrator's take or transcript.
- One narrator per language per topic. A voice from another language keeps its accent: only on the owner's choice.
- `--pick` and `--candidates` only make the channel `anchor.wav`; they never touch a named narrator.
