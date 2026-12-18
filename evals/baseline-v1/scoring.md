# Baseline v1: how each script is scored

Each brief is run twice, once with the local model only (Ollama, qwen3.5:9b) and once with Claude only
(the existing claude-cli login). Same pipeline code, same config, same seed briefs. Only the brain chain changes.

## Level 1: hard gates (pass or fail, per brief and language)
- Plan and script JSON parsed on the first try (record yes/no) and after repair (yes/no).
- `brain/validate.py` check: zero errors after the pipeline's own revise loop.
- Fact-check (reviewer): zero claims left "wrong" or "uncertain" after revision.
- Estimated duration inside the format's min_s..max_s.
- Every `math` expr recomputes to its stated value.
- Topic guide rules: no music or sound analogy outside music and audio categories.
Parity rule: both models pass 100 % of gates.

## Level 2: measured quality (numbers, compare local vs cloud)
- Revise rounds needed; total model calls; wall time; tokens or characters in/out.
- Sentence words: mean and max. Hook words. Estimated seconds vs target.
- Visual variety: count of distinct visual beat types; share of "statement" beats.
- Repetition: repeated 3-word phrases across the script.
- Readability: Flesch reading ease (en), Fernández-Huerta (es).
- Validator warnings count.
Parity rule: local within 10 % of cloud on each measure (lower-is-better measures flipped).

## Level 3: judged quality (blind pairwise)
Judge: Claude via the existing login (assumption for the baseline; Joseph can pick another judge later).
For each brief and language, show the judge the two scripts as A and B, model names hidden, order shuffled,
then judge again with the order swapped. A pair counts as a local win only if it wins both orders; a split is a tie.
Questions, answered A, B or tie, each with one sentence of reason:
1. Which would a first-time viewer understand more easily?
2. Which hook makes a viewer keep watching?
3. Which keeps to exactly one idea and ends on a takeaway?
4. Which uses analogies and visuals that fit this topic (none from unrelated fields)?
5. Which visual beats match what the narration says at that moment?
Parity rule: local wins or ties at least 45 % of pairs per question.

## Level 4: watched quality (small sample)
Render 2 briefs per model (invest-short-bitcoin and econ-lesson-circulo), so Joseph can compare them side by side.
Record: render success, integrated loudness, true peak, duration, and any frame with cut or overflowing text.

## Output
- `results/<model>/<brief>/<lang>/`: plan.json, script.json, review.json, validator.json, log.txt
- `results/grid.csv`: one row per brief x language x model with every level 1 and 2 value
- `results/pairs.csv`: one row per brief x language x question with both judge verdicts
- `results/summary.md`: the parity grid, the steps where local loses most, and the 3 most common local failures
