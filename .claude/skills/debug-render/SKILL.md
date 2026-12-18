---
name: debug-render
description: Find why a build stage failed (Manim render, FFmpeg mix, Drama 3 voice, ACE-Step music, FilmCraft). Use when vc build reports a failed lesson.
---

# Debug a failed build

1. The build report names the lesson, language and stage. Its log is
   `topics\<slug>\lessons\<id>\build\<lang>\logs\<stage>.log`; the GUI shows the same under the lesson.
2. Read the last 40 lines. Typical causes:
   - visuals: a beat the scene can't fit (text too long), a LaTeX error in an `equation` beat, an expression
     rejected by `safe_expr`; rerun with `--stage visuals --force` after fixing the script.
   - voice: Drama 3 out of memory (check `cpu_expert_layers`), anchor missing in `library/voices/<lang>/`.
   - music: ACE-Step not installed or out of VRAM; the procedural pad is the fallback.
   - assemble/qa: FFmpeg path (`tools.ffmpeg` in config), loudness off target.
   - edit: `filmcraft-cli` missing; never blocks delivery.
3. Reproduce the smallest case: one lesson, one language, one stage.
4. Fix the cause in code or script, add a test when the cause was code, and rerun only that stage.
5. GPU stuck: `.zwork/gpu.lock` left by a killed process; delete it only after checking nothing is running.
