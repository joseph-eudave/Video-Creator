# Step card: draw illustration beats with Code2Image

For any agent (Claude Code, Codex, a local model through the MCP server). Longer guide: `CODE2IMAGE_GUIDE.md`.

1. **List the jobs.** `vc code2image todo topics\<topic>` (MCP: `code2image_todo`). Each job in
   `.zwork/code2image/<topic>/jobs.json` has `key`, `prompt`, `size` and the house `style`. No jobs: stop.
2. **Check the tool.** `vc code2image status` must say ready (skill in `~/.claude/skills/code2image-master`,
   Node 22+ on PATH). Not ready: report it and stop; the beats show their icon or label until then.
3. **Draw one job at a time** with the Code2Image Master skill, in `.zwork/code2image/<topic>/<key>/`:
   - the prompt is the brief; the house style is the palette (deep navy `#0F1726`, amber and teal accents,
     flat shapes, soft light);
   - a square PNG at the job's size (1080 x 1080 unless it says otherwise), one clear subject in the middle
     70 %, so captions and the label above it never cover it;
   - **no words, letters or numbers in the picture** (the scene adds the label), no real people, no logos;
   - the physics must be right: whatever the narration says (compression, a wavelength, a reflection) is
     drawn as it is, never as a decoration;
   - simple path is fine (one drawing script, one review); keep the drawing code in the job folder.
4. **Look at it** at phone size (about 400 px wide). Fix anything you cannot read at that size.
5. **Store it.** `vc code2image add topics\<topic> --job <key> --png <file> --source <job folder>`
   (MCP: `code2image_add`). It lands in `library/images/code2image/<key>.png` with its licence sidecar.
6. **Rebuild.** `vc build topics\<topic> --lang <lang>`: only the scenes with a new drawing are made again.

Never: an image-generation model inside Code2Image (its rule and ours), a picture copied from the web, a
drawing that changes what the script says.
