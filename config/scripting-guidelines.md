---
# Machine-readable rules. The writer follows them; the script validator checks them.
version: 1.0
updated: 2026-12-06
languages: [en, es]
max_sentence_words: 20
max_segment_words: {en: 16, es: 20}   # one picture per segment: ~3-6 s on screen, so the picture changes often (es runs longer)
max_lesson_objectives: 1
max_examples: 1                 # only when it is the clearest way to make the idea land
narration_rate_wps: {en: 2.7, es: 2.7}   # after the pace stage (pauses tightened, slow narrators sped up to audio.pace.target_wps); each language gets only the time it needs
hook_max_s: 3
banned_phrases:
  en: ["did you know", "in today's video", "let's dive in", "without further ado", "smash that like",
       "game changer", "mind-blowing", "it's important to note", "basically", "simply put", "as we all know"]
  es: ["¿sabías que", "en el video de hoy", "sin más preámbulos", "vamos a sumergirnos", "dale like",
       "alucinante", "cabe destacar que", "básicamente", "como todos sabemos"]
spanish: {register: "tú", variety: "neutral Latin American", avoid: ["voseo", "regional slang", "vosotros"]}
---

# Scripting guidelines

## The voice in one paragraph

Write like a respected expert who is glad you asked: **clear, warm and exact**. Every sentence earns its place. The tone is friendly without being casual and confident without being loud. Eloquence comes from precise words and a good rhythm, not from flourish. The viewer should finish a lesson feeling they understood something real, quickly, and that the person explaining it respects their time.

## Core rules

1. **One idea per lesson.** Each lesson has exactly one learning objective. If a second idea appears, it becomes its own lesson.
2. **Cut everything that does not teach.** No preamble, no recap of what was just said, no explaining the explanation. If removing a sentence loses nothing, remove it.
3. **Examples only when essential.** Use at most one example, and only when it is the fastest route to understanding. Never add an example to fill time.
4. **Concrete over abstract.** Prefer the precise word to the general one, and the picture on screen to the adjective in the narration.
5. **Short sentences, natural rhythm.** At most 20 words per sentence. Vary length, and land the important word at the end of the sentence.
   Keep each segment to one or two short sentences (at most 16 words in English): every segment is one picture, and the picture should change every few seconds.
6. **Active voice, present tense, second person.** "The transform separates them", not "they are separated by the transform". Speak to the viewer ("you"), never about "the audience".
7. **Professional warmth.** Friendly, never chummy. No slang, hype, clickbait or exclamation marks. Enthusiasm shows in clarity and pace, not in volume.
8. **Accurate and honest.** Never trade correctness for punch. When simplifying, simplify without saying something false.

## Shape of a lesson

| Part | Length | Job |
|---|---|---|
| **Hook** | ≤ 3 s, one sentence | State the surprising fact, question or tension. No greeting, no channel name. |
| **Core** | 2–4 beats | Build the one idea, one step per beat. Each beat pairs with one visual change. |
| **Payoff** | one sentence | The takeaway the viewer could repeat to a friend. End there: no "thanks for watching". |

## Writing for the ear and the screen

- **Write for speech.** Narration is spoken by a voice model: spell symbols as words ("f of t", "two pi"), avoid parentheses, abbreviations and slashes, and write numbers the way they should be said.
- **Do not read the screen aloud.** On-screen text names or labels; the narration explains. The two never duplicate each other, except captions, which mirror the narration for accessibility.
- **Signal what matters.** Name the key term once, clearly, at the moment its visual appears.
- **Time is a budget.** Script length = target duration × narration rate (see the header). Lessons that run over are cut, not sped up.

## Spanish

- Written natively for the Spanish-speaking viewer, not translated word for word. Keep the meaning, structure and timing; let the sentences be Spanish.
- **Neutral Latin American Spanish, "tú" register.** No voseo, "vosotros" or regional slang.
- Use the established Spanish technical term when one exists ("transformada de Fourier", "frecuencia"); keep the English term only when that is what Spanish-speaking specialists actually say.
- The same rules apply: one idea, short sentences, no filler. Spanish runs about 15–25 % longer, so trim words rather than stretching time.

## Do / don't

| Don't | Do |
|---|---|
| "Did you know that every signal is made of sines? Let's dive in!" | "Every signal, even a messy one, is secretly a sum of simple sine waves." |
| "Basically, what the Fourier transform does is it kind of separates things." | "The Fourier transform pulls them apart." |
| "As you can see on the screen, there are three waves here." | "This one is just three: a slow wave, a faster one, and a quick little ripple." |
| "Thanks for watching, see you next time!" | "Each spike tells you which frequency is in there, and how much of it." |

## Validator checklist (automatic)

- [ ] Exactly one objective; every segment serves it.
- [ ] Narration word count ≤ target duration × rate (per language).
- [ ] No sentence over 20 words.
- [ ] Hook in the first sentence, ≤ 3 s at the narration rate.
- [ ] No banned phrase (per language); no exclamation marks.
- [ ] At most one example.
- [ ] No symbols, parentheses or abbreviations in narration.
- [ ] Spanish uses "tú", no voseo or "vosotros".
- [ ] A reviewer pass (LLM) confirms: accurate, professional-warm tone, nothing removable.
