"""Prompts for planner, writer, Spanish writer, reviewer. Each asks for JSON only."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from visuals.beats import DSL_DOC  # noqa: E402

SYSTEM = ("You are the writing engine of an educational video channel. You follow the owner's "
          "scripting guidelines exactly. Reply with one JSON object and nothing else.")

PLAYBOOK = """Platform rules (from the channel's social-media playbook):
- The first sentence is the hook: under 3 seconds spoken, it states a surprising fact, a result, or a question. No greeting, no channel name, no "in this video".
- Show the payoff early: the key visual idea appears in the first 10 seconds.
- One complete idea per video. No "part 2". The last line is a takeaway the viewer could repeat.
- Topics should answer questions people actually search for.
- Accuracy first: never trade correctness for punch. No invented numbers, names or quotes."""


def plan(topic: dict, guidelines_md: str, n_min: int, n_max: int, target_s: int, searches: list[str] | None = None) -> str:
    demand = ("\nWHAT PEOPLE SEARCH (YouTube suggestions, most searched first; prefer lessons that answer these):\n- "
              + "\n- ".join(searches[:15])) if searches else ""
    return f"""Split this topic into micro-lessons for short vertical videos.

TOPIC: {topic['topic']}
AUDIENCE: {topic.get('audience', 'curious adults and teens, no prior knowledge')}
SERIES: {topic.get('series_name') or topic.get('series') or ''}{(' - ' + topic['series_angle']) if topic.get('series_angle') else ''}
SEARCH QUESTION THIS TOPIC ANSWERS: {topic.get('search_question') or '-'}{demand}
OWNER NOTE: {topic.get('creator_note') or '-'}
LESSONS: between {n_min} and {n_max}; each about {target_s} seconds when narrated.

CHANNEL FOCUS: every lesson must fit the series above and the channel's subject (sound, music and audio for this channel). Search suggestions can drift to other meanings of the same words (electrical inverters, unrelated products, song titles): ignore those.
Each lesson has exactly ONE learning objective. Order them so each builds on the previous, but each must stand alone.
Prefer lessons that answer a question people search for.

{PLAYBOOK}

SCRIPTING GUIDELINES (follow them):
{guidelines_md}

Return JSON:
{{"lessons": [{{"id": "kebab-case-id", "title": "short title", "objective": "one sentence",
  "search_question": "the question a viewer would type", "hook_idea": "the surprising fact or question",
  "key_visual": "what the animation shows in the first 10 s", "visual_beats": ["one visual change per beat"],
  "facts_to_verify": ["every factual claim the lesson will rely on"]}}]}}"""


def write_en(lesson: dict, guidelines_md: str, budget_words: int, wps: float, profile_note: str,
             variation: dict) -> str:
    return f"""Write the English narration script for this lesson.

LESSON: {json.dumps(lesson, ensure_ascii=False)}
LENGTH: about {budget_words} words in total ({wps} words per second; {profile_note}). Do not exceed it by more than 10 %.
STYLE FOR THIS VIDEO: hook style "{variation.get('hook_style', 'question')}", pacing "{variation.get('pacing', 'brisk')}".

First write 3 different hooks (each one sentence, at most 8 words), then pick the strongest.
Then write the script: segment s01 starts with the chosen hook; 3 to 6 segments total; each segment is one visual beat.

VISUALS. {DSL_DOC}
Narration is spoken by a voice model: spell symbols and numbers as words, no parentheses, no abbreviations, no exclamation marks.
MATHS: every number you derive from a formula (decibels, frequencies, ratios, octaves, wavelengths) also goes in that segment's "math" list with a plain formula, e.g. {{"claim": "doubling the amplitude adds about six decibels", "expr": "20*log10(2)", "value": 6, "unit": "dB"}}. Allowed in expr: numbers, + - * / ** , sqrt log log10 log2 exp sin cos tan pi, c_sound (343 m/s). The checker recomputes every expr.

{PLAYBOOK}

SCRIPTING GUIDELINES (follow them; the validator checks the header rules):
{guidelines_md}

Return JSON:
{{"hooks": ["...", "...", "..."], "chosen_hook": 0,
  "script": {{"version": "1.0", "project": "{lesson['id']}", "title": "...", "language": "en",
    "audience": "...", "objectives": ["the single objective"],
    "segments": [{{"id": "s01", "kind": "intro|teach|recap", "narration": "...",
                   "on_screen": ["what the animation shows during this line"],
                   "visual": {{"type": "statement", "text": "..."}}, "duration_s": 6,
                   "math": [],
                   "cite": "only when the line states a specific fact, number or date: short source, e.g. NASA, 2023; else omit"}}],
    "ui": {{"title": "on-screen title, max 5 words"}},
    "packaging": {{"title": "platform title, max 60 characters, states the question or payoff, no clickbait",
                   "description": "2 sentences: what the viewer learns", "hashtags": ["2-3 specific tags, no #fyp"],
   "thumbnail_text": "2-5 word title for the thumbnail, same language as the video",
   "thumbnail_prompt": "one visual scene for the thumbnail background, concrete subject, no text"}},
    "sources": ["2-3 reputable URLs that support the claims"]}}}}"""


def write_native(en_script: dict, lang: str, guidelines_md: str, budget_words: int, glossary: dict) -> str:
    names = {"es": "Spanish (neutral Latin American, 'tú' register; no voseo, no vosotros)"}
    return f"""Write this lesson natively in {names.get(lang, lang)}.
Do not translate word for word: keep the meaning, the segment ids, the on_screen beats, the visual beats (translate only their text and labels; keep expr, tex, values and every "demo" recipe exactly) and the timing, but let the sentences be natural {lang}.
Use the established technical terms of the language. Glossary (must use): {json.dumps(glossary, ensure_ascii=False)}
LENGTH: about {budget_words} words in total; trim words rather than adding time.
The first sentence is still the hook: at most 8 words.

ENGLISH SCRIPT: {json.dumps(en_script, ensure_ascii=False)}

SCRIPTING GUIDELINES:
{guidelines_md}

Keep every segment's "math" list exactly (same expr and value); the narration states the same numbers in words.
Return JSON: {{"script": {{...same structure, "language": "{lang}", narration, ui and packaging (title, description, hashtags) in {lang}, sources may stay...}},
  "glossary_proposed": {{"english technical term": "the {lang} term you used", "...": "only terms missing from the glossary above"}}}}"""


def revise(script: dict, problems: list[str], guidelines_md: str) -> str:
    return f"""Revise this script so it passes every check below. Change as little as possible; keep segment ids and on_screen beats.

PROBLEMS:
- """ + "\n- ".join(problems) + f"""

SCRIPT: {json.dumps(script, ensure_ascii=False)}

SCRIPTING GUIDELINES:
{guidelines_md}

Return JSON: {{"script": {{...the full revised script...}}}}"""


def review(script: dict, lesson: dict) -> str:
    return f"""You are the fact-checker and editor for an educational video. Be strict.

LESSON OBJECTIVE: {lesson.get('objective')}
SCRIPT: {json.dumps(script, ensure_ascii=False)}

1. List every factual claim (numbers, names, dates, definitions, formulas, cause and effect). For each, say if it is correct, wrong or uncertain, and give a fix when it is not correct.
2. Flag tone problems: hype, slang, casualness, filler, anything removable without loss.
3. Check that it teaches exactly one idea and that the last line is a takeaway.

Return JSON:
{{"claims": [{{"segment": "s02", "claim": "...", "verdict": "correct|wrong|uncertain", "fix": "...", "cite": "publication or organisation that states it, e.g. NASA, 2023 or Wikipedia, Sine wave; never describe how you checked it; omit for computed numbers"}}],
  "tone": ["segment: problem"], "removable": ["segment: words that add nothing"],
  "one_idea": true, "takeaway_ok": true, "sources": ["URLs that confirm the claims"]}}"""


def review_native(script: dict, en_script: dict, lang: str, lesson: dict) -> str:
    return f"""You are the fact-checker and editor for the {lang} version of an educational video. Be strict.
The English script below was already fact-checked; use it as the reference for meaning, not as proof.

LESSON OBJECTIVE: {lesson.get('objective')}
ENGLISH SCRIPT (reference): {json.dumps(en_script, ensure_ascii=False)}
{lang.upper()} SCRIPT (check this one): {json.dumps(script, ensure_ascii=False)}

1. List every factual claim in the {lang} script (numbers, names, dates, definitions, technical terms). Mark it wrong
   when it is false, when a number or unit differs from the English script, or when a technical term is not the one
   used by {lang} speakers in the field; uncertain when you cannot tell. Give a fix in {lang}.
2. Flag tone problems in {lang}: literal translation, unnatural phrasing, wrong register, filler.

Return JSON:
{{"claims": [{{"segment": "s02", "claim": "...", "verdict": "correct|wrong|uncertain", "fix": "..."}}],
  "tone": ["segment: problem"], "removable": ["segment: words that add nothing"]}}"""
