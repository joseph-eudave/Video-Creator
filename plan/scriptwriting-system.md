# Audience-first script system
## Editorial and implementation guide for Sinwave / Video-Creator

**Status:** Editorial specification, version 1.0  
**Date:** 2026-12-21  
**Runtime source of truth:** `config/scripting-guidelines.md`  
**Pipeline integration:** `pipeline/brain/writer.py` → `pipeline/brain/prompts.py` → `pipeline/brain/validate.py` and review

## 1. Purpose

Create educational videos that people choose to finish because the content is worth their attention. The system should communicate, teach, entertain, persuade and occasionally make people laugh—without deception, manufactured urgency or disrespect.

The editorial standard is simple:

> Earn attention by delivering value. Keep the promise. Leave the viewer better informed than before.

This is not a clickbait framework. It is a structure for making useful ideas clear, memorable and enjoyable.

## 2. What the research supports

The evidence points toward a combination of clear structure, cognitive simplicity, narrative movement and relevant emotional engagement. It does not support treating any one hook formula, joke frequency or video length as a universal law.

### Hook and promise

A 2025 scoping review of video-based science communication describes effective openings as bringing the question or key information forward, using a question, striking statement or relevant everyday connection. The opening should make the topic and its payoff clear rather than delaying the substance.

**Pipeline implication:** begin with the hook in the first spoken sentence and show the relevant visual immediately. The title, thumbnail and hook must agree.

### Narrative progression

A study of 306 science-communication videos from 52 popular YouTube channels found that videos in the more-viewed group were more likely to feature a dramatic question, a moment of change, a clear insight, higher-arousal emotion and a meaningful story. This is an association, not proof that adding drama guarantees views.

A small educational-video study comparing storytelling with traditional explanations found higher average retention and less skipping in more storytelling-oriented videos. It is promising, but not a universal causal rule.

**Pipeline implication:** use a question, progression, change and resolution. A story can be a scientific process, a troubleshooting sequence, a surprising comparison or a problem being solved; it does not require fictional characters.

### Cognitive load and learning

Brame's review of educational-video research recommends signaling important information, segmenting complex material, removing irrelevant material and using complementary audio and visuals. It also discusses the engagement benefits associated with concise videos and energetic narration.

A 2024 meta-analysis of interactive educational videos found a positive learning effect for meaningful learning prompts compared with navigation-only or no interaction. It also warns that poorly timed prompts can split attention.

**Pipeline implication:** one objective per lesson, one idea per visual beat, clear visual emphasis, and occasional questions or predictions that help the viewer think. Do not overload a short video with multiple objectives.

### Humor

A 2025 review of five decades of instructional-humor research highlights that humor's effects depend on its type and context. A meta-analysis of 89 studies on humor and persuasion found a small overall persuasion effect; humor related to the subject was more useful for highly involved audiences, and excessive intensity could reduce effectiveness.

**Pipeline implication:** humor is a tool, not a quota. Prefer jokes that clarify the concept, use an accurate analogy or reward attention. Never sacrifice clarity or trust for a laugh.

### Trust and authenticity

Research and practitioner scholarship on science communication emphasizes the value of authenticity, accessible authority and not cynically manipulating viewers. Audience-survey research on science YouTube also identifies clear topic introduction and a conclusion as important structural features.

**Pipeline implication:** say what is known, what is uncertain, what the evidence supports and where an analogy or recommendation stops applying.

## 3. The default story: hook → orientation → progression → payoff → bridge

A short video should feel like a complete miniature journey.

| Stage | Viewer question | Writing job |
|---|---|---|
| Hook | "Why should I care?" | Show a real surprise, problem, question or outcome. |
| Orientation | "What am I about to understand?" | Identify the subject and the value of the answer. |
| Progression | "How does this work?" | Explain the mechanism in a sequence of connected steps. |
| Rehook | "What changes now?" | Introduce a real complication, contrast or consequence when needed. |
| Demonstration | "Can I see it?" | Make the idea observable with animation, sound, comparison or one example. |
| Payoff | "So what is the answer?" | Resolve the hook and state the useful insight. |
| Bridge | "What related idea is worth exploring?" | Offer a specific next lesson only after the current lesson is complete. |

### A practical timing model

For a 60-second video, use this as a starting point, not a rigid formula:

- 0–3 s: hook and first relevant visual.
- 3–8 s: orientation and promise.
- 8–38 s: two to four progressive teaching beats.
- 38–50 s: demonstration, implication or final contrast.
- 50–57 s: answer and takeaway.
- 57–60 s: optional next-video bridge.

The existing pipeline's duration profiles and narration word budgets remain authoritative. Do not pad a 30-second idea to fit a 60-second target.

## 4. Hook design

Generate three materially different options, not three paraphrases.

1. **Question:** a specific question with a real answer in the video.
2. **Result first:** show the surprising outcome, then explain it.
3. **Misconception / contrast:** state the common expectation and the verified correction.

Other useful patterns:
- Everyday relevance: connect the concept to a familiar experience.
- Concrete problem: show a failure the viewer may recognise.
- Scale or comparison: compare two things whose relationship is informative.
- Demonstration: let the visual or sound create the question.

Reject a hook if:
- The script cannot answer it.
- It exaggerates the stakes or certainty.
- It implies a secret, conspiracy or withheld truth without evidence.
- It could describe hundreds of unrelated videos.
- It promises a result the video does not deliver.

A good hook is not necessarily loud. It is specific, relevant and answerable.

## 5. Teaching architecture: one idea, visible progress

Use this sequence when it fits:

1. **Name it:** identify the concept in familiar language.
2. **Explain it:** show the mechanism or causal relationship.
3. **Make it concrete:** demonstrate it, compare it or use one carefully selected example.
4. **Apply it:** explain why it matters or what the viewer can now do.
5. **Compress it:** state the takeaway in one accurate sentence.

A useful beat should do at least one of these:
- Add a necessary fact.
- Explain a cause or mechanism.
- Change the viewer's mental model.
- Show evidence or an observable result.
- Address a meaningful limitation.
- Move the viewer toward the answer.

If a line does none of these, remove it.

## 6. Humor: optional, relevant, kind

Use one clean humorous moment when it improves comprehension or memorability. Useful devices include:
- Incongruity: a true expectation is reversed.
- Analogy: a difficult mechanism is compared with a familiar one.
- Personification: an abstract system gets a simple, accurate personality.
- Understatement: a restrained line after an unexpectedly large result.
- Callback: a small detail from the opening returns with new meaning.

Avoid:
- Punching down or making beginners feel foolish.
- Sarcasm that can sound contemptuous.
- Meme references that will age quickly.
- Random jokes unrelated to the lesson.
- Overstating a scientific claim for comic effect.

The test is not "Is this funny in the writer's head?" It is "Will a viewer understand the idea more easily, and will the joke still feel respectful?"

## 7. Ethical persuasion and commercial content

For product, tool or recommendation videos, use a transparent decision structure:

- The problem or job to be done.
- The criteria that matter.
- The evidence or demonstration.
- Who the option suits.
- Limitations, costs and credible alternatives.
- A proportionate next action.

Disclose sponsorships, affiliate relationships and other material incentives. Distinguish measured results from personal judgment. Never fabricate a testimonial or imply that a product solves more than it does.

The pipeline should not optimize conversion at the expense of truth. A recommendation that is not right for a viewer should say so.

## 8. The ending: complete resolution, then optional continuity

The ending has two distinct jobs:

**First: close today's loop.**
- Answer the opening question.
- Deliver the promised information or result.
- State the takeaway.
- Do not end with "thanks for watching" or a generic subscription request.

**Second: open tomorrow's door, if useful.**
- Name a specific connected concept.
- Explain why it follows naturally.
- Do not imply that the current video is incomplete.
- Do not use "part two" as a substitute for a complete lesson.

Example:
- Resolution: "A compressor reduces dynamic range by turning down signal above the threshold."
- Bridge: "Next, see why attack and release change the way that compression feels."

The bridge should be stored separately from the spoken payoff so the editor can omit it when time is tight. In this documentation-only pass, `editorial.next_video_hook` is metadata and is not automatically spoken or rendered. The current reviewer explicitly expects the final narration line to be the takeaway. If a later implementation chooses to speak the bridge, update the writer and reviewer prompts together so the takeaway still lands before it.

## 9. Pipeline contract

### Existing architecture

The repository already has a useful foundation:
- `config/scripting-guidelines.md` is loaded by `pipeline/brain/guidelines.py`.
- `pipeline/brain/writer.py` injects the guidelines into planning, English writing, native-language writing and revision.
- `pipeline/brain/prompts.py` asks for three hook variants, a selected hook, short visual segments, one objective, sources and a JSON script.
- `pipeline/brain/schemas.py` validates the structured response while allowing additional fields.
- The review prompt checks factual claims, tone, removable material, one idea and the takeaway.
- Fact checking and visual validation are separate gates; keep them separate.

### Recommended output metadata

Keep the current segment schema stable. Add optional top-level editorial metadata; do not make it narration or a visual instruction:

```json
{
  "editorial": {
    "viewer_problem": "What the viewer is trying to understand or solve",
    "promise": "The exact value promised by the hook",
    "learning_outcome": "One observable outcome",
    "story_question": "The question opened in the first seconds",
    "resolution": "The answer delivered by the final teaching beat",
    "humor_device": "none | analogy | incongruity | understatement | callback | personification",
    "cta": "One useful action, or an empty string",
    "next_video_hook": "A specific bridge after the resolution, or an empty string"
  }
}
```

The current JSON schema allows extra properties, so this metadata can be introduced without changing existing segment consumers. Do not let a renderer infer speech from metadata.

### Prompt changes recommended for the next implementation pass

1. In `prompts.write_en`, require the model to plan the viewer problem, promise, story question, resolution and optional next-video bridge before writing.
2. Keep the current three hook variants and selection, but score them for relevance, specificity, factual support and promise-match—not curiosity alone.
3. Ask for progression across beats and at most two genuine rehooks. Rehooks must add a new development, not repeat the opening.
4. Add the `editorial` object to the returned script JSON.
5. In `prompts.review`, check that the opening is answered, the payoff is complete, the bridge is optional and honest, humor is relevant, and persuasion discloses material limitations.
6. Preserve the current word limits, narration rate, visual beat DSL, math checking, source citations and bilingual native-writing process.
7. Keep a failed honesty or accuracy check as a hard failure, regardless of an engagement score.

### Validation strategy

**Deterministic checks**
- Existing sentence, segment, hook-duration, banned-phrase, objective, word-budget and language checks.
- Ensure the bridge is separate metadata, not a replacement for the payoff.
- Ensure one CTA at most.
- Reject unsupported superlatives, invented numbers and unsupported certainty where detectable.

**Model review**
- Does the hook match the content?
- Does each beat add information or move the explanation?
- Is the mechanism actually explained?
- Is the opening question answered explicitly?
- Is the takeaway repeatable and accurate?
- Is humor connected to the lesson and respectful?
- Are recommendations transparent about limitations?
- Does the next-video bridge describe a real related topic?

**Human spot-check**
- Listen to the narration without visuals.
- Watch without sound to test whether the visuals carry the structure.
- Confirm the opening earns attention and the ending feels complete.
- Verify every cited claim against the source, not merely the generated citation string.

## 10. Evaluation: optimize for satisfaction, not just retention

Track the current playbook metrics, but interpret them together:
- Viewed vs. swiped away: does the opening match the viewer's interest?
- First 3–10 second retention: does the hook get to the point?
- Retention dips: which sentence, transition or visual loses clarity?
- Average view duration and percentage viewed: is the pacing appropriate?
- Rewatches: is a moment useful or confusing?
- Shares and saves: did the viewer find it useful or worth passing on?
- Comments: what did viewers misunderstand, challenge or want explained?
- Negative feedback and corrections: did the video overpromise or confuse?

A high retention curve is not proof of learning or trust. Use viewer questions, corrections and follow-up behavior to improve the next scripts. Run controlled comparisons where possible; change one major variable at a time.

## 11. Research references

1. Brame, C. J. (2016). *Effective Educational Videos: Principles and Guidelines for Maximizing Student Learning from Video Content.* CBE—Life Sciences Education. https://pmc.ncbi.nlm.nih.gov/articles/PMC5132380/
2. Muñoz Morcillo et al. (2025). *Evaluating video-based science communications practices: a scoping review.* Journal of Science Communication. https://jcom.sissa.it/article/pubid/JCOM_2403_2025_V01/
3. *A Good Story Well Told: Storytelling Components That Impact Science Video Popularity on YouTube.* Frontiers in Communication (2020). https://www.frontiersin.org/journals/communication/articles/10.3389/fcomm.2020.581349/full
4. Ly, A., Zhu, T. & Petersen, A. (2024). *Evaluating Storytelling Videos Using YouTube Analytics.* SIGCSE TS 2024. https://sigcse2024.sigcse.org/details/sigcse-ts-2024-posters/28/Evaluating-Storytelling-Videos-Using-YouTube-Analytics
5. Zhou, W. Z. & Lee, J. C. (2025). *Teaching and learning with instructional humor: a review of five-decades research and further direction.* Frontiers in Psychology. https://pmc.ncbi.nlm.nih.gov/articles/PMC11814177/
6. Walter, N. et al. (2018). *A Priest, a Rabbi, and a Minister Walk into a Bar: A Meta-Analysis of Humor Effects on Persuasion.* Human Communication Research. https://academic.oup.com/hcr/article-abstract/44/4/343/4992917
7. *What Comprises a Successful Educational Science YouTube Video? A Five-Thousand User Survey on Viewing Behaviors and Self-Perceived Importance of Various Variables Controlled by Content Creators.* Frontiers in Communication (2020). https://www.frontiersin.org/journals/communication/articles/10.3389/fcomm.2020.600595/full
8. *The effectiveness of enhanced interaction features in educational videos: a meta-analysis.* Interactive Learning Environments (2024). https://doi.org/10.1080/10494820.2022.2123002

These studies support design principles and associations; they do not establish a universal formula for virality. The pipeline should validate its own choices against its own audience data.
