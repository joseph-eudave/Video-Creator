# Explainer plans: patterns that work

Pick the pattern that matches the brief, then fill in parts from `list_parts`.

| Brief says | Beats |
|---|---|
| "what's inside X" | whole 2 s -> apart 4-5 s (3 labels) -> close on the 2-3 key parts 4 s (labels) |
| "how X turns sound into ..." / "why X moves" | whole -> apart -> close on the moving parts + their neighbours, move with sound, glow the part where the signal is made |
| "name the parts of X" | whole -> apart (labels, max 5) -> together |
| "what does part P do" | whole -> apart (only the parts above P, so P shows) -> close on P and what touches it |
| "how fast / how much" | close with move `steady` and a title; the narration gives the number |

Choosing the sound:
- microphones: `drums_and_voice` (hits, then singing); speakers: `bass_beat`;
  a part that reacts to pitch: `sweep`; something that hums: `tone`.
- In Video-Creator, use `"sound": "file"` with the scene's narration or music so the movement
  follows the real audio.

Camera: it turns slowly the whole clip; each beat's shot fits its parts, leaving the top
for the title and the bottom for the sound wave. If a close-up looks crowded, close in on
fewer parts. If a label points at empty space, the part is hidden behind another: label a
different part or close in on it.

Small-model tips (for prompts and step engines):
- Give the model `plan-prompt` output as is, and `plan-schema` as structured output.
- Temperature 0.2. If the check finds problems, send back the `problems` list (where,
  problem, fix) and ask for the whole plan again; two rounds are enough in tests.
- `tools/local_plans.py` runs the 8 briefs in `evals/explainer_briefs.jsonl` on any
  OpenAI-compatible server (LM Studio, Ollama) and scores them.
