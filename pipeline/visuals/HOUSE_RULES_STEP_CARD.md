# Step card: house rules for looks

**Goal:** no template look (typewriter text, glow, bouncy easing, gradients, fade-everything, emoji) and a
steady rhythm: something new every 2–4 s.

**Input:** the script's visual beats and any Manim code. **Output:** errors and warnings in `vc check`.

Tools: MCP `house_rules_check`, or `vc check <topic>` (runs with the other script rules).

## Steps
1. Write visuals with the rules in mind (they are in the writer's prompt, `RULES_DOC`).
2. Run `vc check <topic>`.
3. **Errors** (banned look): change the beat's style. Each error says what to use instead.
4. **Warnings** (rhythm): same picture type more than twice in a row, more than 8 s on one still beat, more
   than one display font, more than 3 colours in code, on-screen text that repeats the narration word for word.
   Fix them unless there is a reason; the reviewer's house_style score looks at the same things.

## Rules
- Only style fields and code are checked; what the text says ("echoes bounce") is never a look.
- Do not add a rule here without a test in tests/test_house_rules.py.
