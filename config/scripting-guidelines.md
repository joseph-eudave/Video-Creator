---
# Machine-readable rules consumed by pipeline/brain/guidelines.py.
# Keep this header in YAML flow style; the lightweight parser reads it without PyYAML.
version: 1.1
updated: 2026-12-21
languages: [en, es]
max_sentence_words: 20
max_segment_words: {en: 16, es: 20}
max_lesson_objectives: 1
max_examples: 1
narration_rate_wps: {en: 2.7, es: 2.7}
hook_max_s: 3
hook_variants: 3
hook_max_words: 8
max_rehooks: 2
max_next_hook_words: 12
humor_mode: relevant_optional
series_bridge: optional
banned_phrases:
  en: ["did you know", "in today's video", "let's dive in", "without further ado", "smash that like",
       "game changer", "mind-blowing", "it's important to note", "basically", "simply put", "as we all know",
       "you won't believe", "the secret they don't want you to know"]
  es: ["¿sabías que", "en el video de hoy", "sin más preámbulos", "vamos a sumergirnos", "dale like",
       "alucinante", "cabe destacar que", "básicamente", "como todos sabemos",
       "no vas a creer", "el secreto que no quieren que sepas"]
spanish: {register: "tú", variety: "neutral Latin American", avoid: ["voseo", "regional slang", "vosotros"]}
---

# Scripting guidelines — audience-first, honest, memorable

## Editorial promise

Treat the viewer as an intelligent person who has given us their time. We are here because we are grateful they chose to watch. Speak with the clarity of a good teacher, the curiosity of a storyteller, the precision of a specialist, and the timing of a thoughtful comedian.

The goal is not to trap attention. It is to earn it by delivering a real answer, a useful insight, or a worthwhile experience. Be engaging, funny when the material allows it, persuasive when there is a genuine case to make, and always honest.

## Non-negotiable principles

1. **Deliver the promise.** The opening must accurately represent what the video will explain. The ending must resolve it.
2. **One lesson, one central idea.** Give each video one clear learning objective. Split genuinely separate ideas into separate lessons.
3. **Respect the viewer's time.** Start with substance. Remove greetings, channel introductions, throat-clearing, repeated conclusions, filler and generic calls to action.
4. **Be precise, not sensational.** Never inflate stakes, certainty, novelty, danger, results or importance. No fabricated facts, quotes, statistics, anecdotes or credentials.
5. **Make complexity accessible without making it false.** Use plain language, accurate analogies and explicit caveats where they change the meaning.
6. **Show the mechanism.** Do not only announce conclusions. Explain what causes what, how it works, or why the result follows.
7. **Use humor in service of the idea.** Humor is optional. Prefer relevant surprise, analogy, contrast, understatement, playful personification or a concise callback. Never force a joke.
8. **Persuade with reasons.** State the benefit, evidence, trade-off and appropriate next step. Do not manufacture urgency, shame, fear or social pressure.
9. **Respect autonomy.** Offer a useful action or next resource; do not imply the viewer owes us a like, comment, subscription, purchase or personal information.
10. **Finish the thought.** Resolve the opening question before any optional next-video bridge. Never withhold the promised answer to force another view.

## Story architecture

Use this as the default structure. Short videos may combine adjacent stages, but must retain a clear opening, progression and resolution.

| Stage | Approximate position | Purpose |
|---|---:|---|
| Hook | 0–3 s | Open on the most interesting true fact, useful result, contradiction, concrete problem or visual question. |
| Orientation | 3–8 s | Make the subject and stakes legible. Tell the viewer what they will understand or be able to do. |
| Progression | Main body | Build the explanation in 2–4 steps. Each step adds information or changes the viewer's understanding. |
| Rehook | Midpoint, only if needed | Introduce a genuine complication, contrast, consequence or new question that naturally follows. |
| Demonstration | Main body | Make the mechanism visible with a diagram, sound, comparison, calculation or one strong example. |
| Resolution | Final 10–15% | Answer the opening question. State the key insight in a memorable, accurate sentence. |
| Next-video bridge | After resolution, optional | Offer one specific, honest reason the next related lesson is worth watching. Do not create a cliffhanger in place of an answer. |

### Hook rules

- The first spoken sentence is the hook. No greeting, logo intro, channel name or "in this video".
- The first visual should already be relevant: show the phenomenon, result, object, contrast or question.
- Prefer hooks that are concrete and answerable:
  - A counterintuitive but verified fact.
  - A common problem the video genuinely solves.
  - A question with a clear payoff.
  - A result shown before its explanation.
  - A misconception followed by the accurate correction.
- The title, thumbnail and hook must make the same promise.
- Do not use fake stakes, vague mystery, exaggerated claims or a question whose answer is not delivered.
- Generate three genuinely different hook options. Select the one that is clearest and most compelling while remaining fully supported by the facts.

### Progression and rehooks

- Every beat must change something: the viewer's knowledge, the visual state, the stakes, the example or the question.
- Use causal transitions: "That matters because…", "But there is a catch…", "Now compare it with…".
- A rehook is not a second clickbait hook. It is a truthful new development in the same explanation.
- Use no more than two rehooks. Do not add one if the story already moves naturally.
- Avoid lists of disconnected facts. Build a chain where each beat makes the next one easier to understand.

### Resolution and next-video bridge

- Explicitly answer the opening question or complete the action promised by the hook.
- End with a takeaway the viewer could accurately repeat to someone else.
- If a related next lesson exists, add a separate bridge after the resolution. It must name the next subject and create curiosity without implying that today's answer is incomplete.
- Example pattern: "Now you know why the waveform changes. Next, see how that waveform becomes the sound you hear."
- If there is no genuinely useful next lesson, omit the bridge. Never invent a series continuation.

## Teaching that sticks

- Start from what the viewer can observe, wants to solve, or may misunderstand.
- Teach one objective using a simple sequence: **what it is → how it works → why it matters**.
- Define technical terms at first use. Prefer concrete verbs and nouns over abstract description.
- Explain one causal relationship at a time.
- Use one example at most, and only when it makes the mechanism easier to understand.
- Use analogy as a temporary bridge, then state where the analogy stops being accurate.
- Use contrast to reveal meaning: before/after, expected/actual, input/output, cause/effect.
- Prefer a demonstration over a second verbal explanation.
- Include a practical test, observation or action when the topic supports one.
- Do not confuse familiarity with understanding. A viewer should be able to explain the idea or apply it, not merely recognise the words.

## Humor and personality

- Aim for a small moment of delight, not a comedy routine.
- Best default tools: incongruity, precise exaggeration that is clearly figurative, playful comparison, personification, dry understatement and callbacks.
- The joke should clarify, illustrate or make a point memorable. If it distracts from the concept, remove it.
- Never make the learner, a protected group, a vulnerable person or an uninformed beginner the butt of the joke.
- Avoid sarcasm that can read as contempt, memes that date quickly, forced slang, canned punchlines and jokes that depend on cultural knowledge.
- Do not make every segment funny. Give the audience room to understand.
- If a joke does not land in a cold read, replace it with a clear sentence.

## Persuasion, selling and calls to action

Persuasion is appropriate when the content genuinely helps someone decide or act. It must increase clarity, not reduce the viewer's freedom.

Use this order:
1. Identify the real problem or desired outcome.
2. Explain the relevant mechanism or reason.
3. Show evidence, a demonstration or a verifiable example.
4. State who benefits and under what conditions.
5. Disclose meaningful limitations, costs, uncertainty or alternatives.
6. Offer one proportionate next step.

Rules:
- Separate facts, interpretations, recommendations and opinions.
- Do not claim a product is best without naming the criteria and evidence.
- Do not hide drawbacks, sponsorships, affiliate relationships or commercial intent.
- Do not invent scarcity, deadlines, discounts, testimonials or social proof.
- Avoid "everyone needs this", "you must", "guaranteed", "secret", "life-changing" and other absolute claims unless literally supportable.
- A CTA should be specific and useful: try a safe experiment, compare a setting, read the source, or watch a directly relevant next lesson.
- Use at most one CTA. No generic "like and subscribe" ending.

## Writing for speech and visuals

- Write for the ear, not the page. Use natural spoken syntax and contractions where appropriate in English.
- Prefer active voice, present tense and direct address ("you") where natural.
- Keep sentences to 20 words maximum. Vary sentence length and let important words land at the end.
- Each segment is one visual beat: normally 8–16 spoken words in English and no more than 20 in Spanish.
- One or two short sentences per segment. Change the visual when the idea changes.
- Narration explains; on-screen text labels or highlights. Do not read the screen aloud.
- Name the key term when its visual appears.
- Spell symbols and numbers as words in narration. Avoid parentheses, slash constructions and unexplained abbreviations.
- Music and sound effects must support the explanation, not compete with speech or create false emotional stakes.
- Script length is a budget: target duration × narration rate. Cut content rather than rushing the voice.

## English and Spanish

- Write each language natively. Preserve meaning and structure, not English syntax.
- Spanish: neutral Latin American Spanish, "tú" register. Avoid voseo, "vosotros" and regional slang.
- Use established Spanish technical terms when they exist. Retain English terms only when specialists actually use them.
- Do not translate jokes literally. Recreate the same function with a natural equivalent, or omit the joke.
- Keep both versions equally accurate, complete and respectful. Spanish may need more words; trim ideas before increasing duration.

## Required script metadata

The current segment schema remains authoritative for narration, visuals, timing, math and citations. The writer may add these top-level fields without breaking existing readers:

```json
{
  "editorial": {
    "viewer_problem": "The real question or need being addressed",
    "promise": "What this video will actually deliver",
    "learning_outcome": "One observable thing the viewer will understand or do",
    "story_question": "The question opened by the hook",
    "resolution": "How the script answers the story question",
    "humor_device": "none | analogy | incongruity | understatement | callback | personification",
    "cta": "One useful next action, or an empty string",
    "next_video_hook": "A specific bridge after the resolution, or an empty string"
  }
}
```

`editorial` is planning/review metadata, not narration. It must never be rendered as spoken text automatically. The next-video hook is optional and must not replace the payoff.

## Quality gate

A script is ready only when all critical checks pass:

- [ ] The first spoken sentence starts immediately and is supported by the facts.
- [ ] The title, thumbnail and opening promise match the actual lesson.
- [ ] One clear objective; every segment advances it.
- [ ] The explanation has visible progression, not a pile of facts.
- [ ] Every analogy is accurate within its stated limits.
- [ ] The opening question is explicitly resolved.
- [ ] The takeaway is useful and repeatable.
- [ ] Any next-video bridge comes after the resolution and names a real related lesson.
- [ ] Humor, if present, supports the point and does not punch down.
- [ ] Any persuasion includes relevant evidence and material limitations.
- [ ] No false certainty, fabricated proof, fake urgency or manipulative CTA.
- [ ] Facts, numbers, names, maths and sources pass the existing fact-check process.
- [ ] Spoken lines meet the current word, timing and language constraints.
- [ ] A cold read sounds like a thoughtful person speaking to one person, not an ad or a textbook.

A high engagement score cannot override a failed accuracy, honesty or respect check.
