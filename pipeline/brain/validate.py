"""Rule checks for a lesson script, from the scripting guidelines and the social-media playbook.

Errors block the lesson (the writer must revise); warnings are reported.
Checks: structure, sentence length, banned phrases, exclamation marks, symbols and digits
in narration, hook length, example count, estimated duration vs platform profiles,
Spanish register (tú; no voseo, no vosotros).
"""

from __future__ import annotations

import re

SENT_SPLIT = re.compile(r"(?<=[.?!…])\s+|(?<=[.?!…])$")
WORD = re.compile(r"[\wáéíóúüñÁÉÍÓÚÜÑ'’-]+", re.UNICODE)
SYMBOLS = re.compile(r"[()\[\]{}/\\=+*^%&<>|#@~_]")
EXAMPLE = {"en": re.compile(r"\b(for example|for instance|e\.g\.)", re.I),
           "es": re.compile(r"\b(por ejemplo|por caso)", re.I)}
VOSEO = re.compile(r"\b(vos|tenés|podés|sabés|querés|sos|mirá|fijate|pensá|imaginá|decís|hacés|vení)\b", re.I)
VOSOTROS = re.compile(r"\b(vosotros|vosotras|os|habéis|sois|podéis|tenéis|sabéis|queréis|vuestro|vuestra)\b", re.I)


def sentences(text: str) -> list[str]:
    return [s.strip() for s in SENT_SPLIT.split(text.strip()) if s and s.strip()]


def words(text: str) -> list[str]:
    return WORD.findall(text)


def check(script: dict, lang: str, rules: dict, profiles: dict | None = None, strict_length: bool = False) -> dict:
    """strict_length: a script estimated more than 5 s under a profile's minimum is an error (writer mode)."""
    errors, warnings = [], []
    segs = script.get("segments") or []
    if not segs:
        return {"ok": False, "errors": ["no segments"], "warnings": [], "stats": {}}
    ids = [s.get("id") for s in segs]
    if len(set(ids)) != len(ids):
        errors.append("duplicate segment ids")
    for s in segs:
        if not re.fullmatch(r"s\d{2,3}", str(s.get("id", ""))):
            errors.append(f"bad segment id {s.get('id')!r}")
        if not str(s.get("narration", "")).strip():
            errors.append(f"{s.get('id')}: empty narration")
    if len(script.get("objectives", [])) > rules.get("max_lesson_objectives", 1) and lang == "en":
        warnings.append(f"{len(script['objectives'])} objectives listed; the guidelines allow "
                        f"{rules.get('max_lesson_objectives', 1)}")

    max_w = rules.get("max_sentence_words", 20)
    seg_w = rules.get("max_segment_words")
    seg_w = int(seg_w.get(lang, seg_w.get("en", 0)) if isinstance(seg_w, dict) else seg_w or 0)
    banned = [b.lower() for b in rules.get("banned_phrases", {}).get(lang, [])]
    wps = float(rules.get("narration_rate_wps", {}).get(lang, 2.6))
    full = " ".join(str(s.get("narration", "")) for s in segs)
    for s in segs:
        text = str(s.get("narration", ""))
        sid = s.get("id")
        for sent in sentences(text):
            n = len(words(sent))
            if n > max_w:
                errors.append(f"{sid}: sentence of {n} words (max {max_w}): {sent[:60]}…")
        n_seg = len(words(text))
        if seg_w and n_seg > seg_w and not s.get("demo"):
            errors.append(f"{sid}: {n_seg} words in one segment (max {seg_w}); split it into two segments, "
                          f"each with its own visual, so the picture changes")
        low = text.lower()
        for b in banned:
            if b in low:
                errors.append(f"{sid}: banned phrase {b!r}")
        if "!" in text or "¡" in text:
            errors.append(f"{sid}: exclamation mark")
        if SYMBOLS.search(text):
            errors.append(f"{sid}: symbol or bracket in narration (write it as spoken words)")
        if re.search(r"\d", text):
            warnings.append(f"{sid}: digits in narration; spell numbers as they should be said")
    ex = EXAMPLE.get(lang)
    if ex and len(ex.findall(full)) > rules.get("max_examples", 1):
        errors.append(f"more than {rules.get('max_examples', 1)} example")

    first = sentences(str(segs[0].get("narration", "")))
    hook_words = len(words(first[0])) if first else 0
    hook_s = hook_words / wps
    hook_max = float(rules.get("hook_max_s", 3))
    if hook_s > hook_max + 0.5:
        errors.append(f"hook takes ~{hook_s:.1f}s ({hook_words} words); max {hook_max:.0f}s")
    elif hook_s > hook_max:
        warnings.append(f"hook takes ~{hook_s:.1f}s; aim for ≤ {hook_max:.0f}s")

    if lang == "es":
        if VOSEO.search(full):
            errors.append(f"voseo: {VOSEO.search(full).group(0)!r} (use tú)")
        if VOSOTROS.search(full):
            errors.append(f"vosotros form: {VOSOTROS.search(full).group(0)!r} (use tú / ustedes)")

    total_words = len(words(full))
    est_s = total_words / wps + 0.5 * len(segs)          # breaths and lead-ins between lines
    for name, p in (profiles or {}).items():
        if est_s > p.get("max_s", 1e9):
            errors.append(f"{name}: ~{est_s:.0f}s estimated, over the {p['max_s']}s maximum")
        elif strict_length and est_s < p.get("min_s", 0) - 5:
            errors.append(f"{name}: ~{est_s:.0f}s estimated, under the {p['min_s']}s minimum; add substance, not filler")
        elif est_s < p.get("min_s", 0):
            warnings.append(f"{name}: ~{est_s:.0f}s estimated, under the {p['min_s']}s minimum")

    stats = {"words": total_words, "estimated_s": round(est_s, 1), "hook_words": hook_words,
             "segments": len(segs), "wps": wps}
    return {"ok": not errors, "errors": errors, "warnings": warnings, "stats": stats}
