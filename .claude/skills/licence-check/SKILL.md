---
name: licence-check
description: Check the licence of a model, library, dataset, font or sound before the pipeline uses it. Use whenever a new dependency or asset is proposed.
---

# Licence check

Sinwave is monetised, so every model, weight file, library and asset must allow commercial use.

1. Read the licence at its source: the repo's LICENSE file and, for models, the model card on Hugging Face.
   Code and weights often differ (MIT code, non-commercial weights). Read both.
2. Note: licence name, commercial use yes/no, revenue or user caps (e.g. "free under US$1M/year"),
   attribution required (and where: video description, credits), restrictions (no voice cloning of real
   people, no hosting as a service), and the date you read it.
3. Verdict: allowed / allowed with conditions / blocked. Non-commercial (CC-BY-NC, research-only) is blocked.
4. Record it:
   - deny-by-default gate: `pipeline/licence.py` (patterns and engine entries),
   - per-asset sidecars in `library/` when it is a sound or font,
   - and in the PR description with the links you read.
5. If the licence is unclear, say so and treat it as blocked until the owner decides.
