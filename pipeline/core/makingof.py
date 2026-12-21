"""Proof of process: a making-of record next to every video that is ready to publish (research 2026-12-20,
suggestion 5).

YouTube's reviewers judge whether a channel is "inauthentic", and an appeal goes better with the real project
files: scripts, sources, review rounds, voice recordings. Those live in topics/<topic>/ while a video is built,
and topics/ gets cleaned up. So when a video is copied to output/<topic>/, its record is copied too:

    output/<topic>/making-of/<lesson>-<lang>/
        README.md        what this is, and the owner's input
        MANIFEST.json    every file with its size and SHA-256, and when the record was made
        topic/           topic.json, plan.json, source.txt
        lesson/          script.*.json, review.*.json (fact-check), facts / fact list, sources.*.md,
                         owner_input.json, voice.json, history/ (earlier script versions), edits/ (Editor proposals)
        build/           timing, voice check, licences, QA, delivery, sound effects, timeline, logs/,
                         review/ (scored rounds: review.json, auto.json, TASK.md, frame0.png)
        voice/           the voice takes of this language (the narration as recorded)
        publish/         package.json, title.txt, description.txt

Copied again when a file changed (same rule as the videos). Files over MAX_BYTES are listed in the manifest but
not copied. output/ is not in git; the owner keeps it (Syncthing / backup).
"""

from __future__ import annotations

import hashlib
import json
import shutil
import time
from pathlib import Path

from . import owner_input

MAX_BYTES = 50 * 1024 * 1024
TOPIC = ["topic.json", "plan.json", "source.txt"]
LESSON = ["script.*.json", "review.*.json", "facts*.json", "factlist*.json", "sources.*.md", "owner_input.json",
          "voice.json", "history/*", "edits/*.json"]
BUILD = ["timing.json", "voice-check.json", "voice-engine.json", "licences.json", "qa.json", "deliver.json",
         "sfx.json", "timeline.json", "words.json", "logs/*", "review/review.json", "review/round-*/auto.json",
         "review/round-*/TASK.md", "review/round-*/frame0.png"]
PUBLISH = ["package.json", "title.txt", "description.txt"]


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sources(topic_dir: Path, lesson: str, lang: str) -> list[tuple[Path, str]]:
    """(file, its path inside the record) for every file that belongs in the record and exists."""
    topic_dir = Path(topic_dir)
    ldir = topic_dir / "lessons" / lesson
    groups = [("topic", topic_dir, TOPIC), ("lesson", ldir, LESSON), ("build", ldir / "build" / lang, BUILD),
              ("voice", ldir / "voice" / lang, ["*.wav", "*.json"]),
              ("publish", topic_dir / "out" / "publish" / f"{lesson}-{lang}", PUBLISH)]
    out, seen = [], set()
    for name, base, pats in groups:
        if not base.is_dir():
            continue
        for pat in pats:
            for f in sorted(base.glob(pat)):
                if f.is_file() and f not in seen:
                    seen.add(f)
                    out.append((f, f"{name}/{f.relative_to(base).as_posix()}"))
    return out


def _fresh(src: Path, dst: Path) -> bool:
    return dst.exists() and dst.stat().st_size == src.stat().st_size and int(src.stat().st_mtime) <= int(dst.stat().st_mtime)


def write(topic_dir: Path, lesson: str, lang: str, dest_topic: Path, log=print) -> Path | None:
    """Copy the record of one video into <dest_topic>/making-of/<lesson>-<lang>/. Returns the folder, or None when
    the lesson has nothing to record."""
    files = sources(topic_dir, lesson, lang)
    if not files:
        return None
    rec = Path(dest_topic) / "making-of" / f"{lesson}-{lang}"
    rec.mkdir(parents=True, exist_ok=True)
    manifest, copied, skipped = [], 0, []
    for src, rel in files:
        size = src.stat().st_size
        entry = {"file": rel, "bytes": size}
        if size > MAX_BYTES:
            skipped.append(rel)
            entry["not_copied"] = "too large"
            manifest.append(entry)
            continue
        dst = rec / rel
        if not _fresh(src, dst):
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            copied += 1
        entry["sha256"] = _sha(dst)
        manifest.append(entry)
    own = owner_input.status(Path(topic_dir) / "lessons" / lesson)
    (rec / "MANIFEST.json").write_text(json.dumps({"lesson": lesson, "language": lang, "topic": Path(topic_dir).name,
                                                   "made_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                                   "owner_input": own, "files": manifest}, indent=1,
                                                  ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [f"# Making-of record: {Path(topic_dir).name} / {lesson} ({lang})", "",
             "Proof of how this video was made, kept for YouTube's monetization review and any appeal: the script",
             "and its versions, the fact list and sources, the fact-check and review rounds, the owner's own input,",
             "the voice takes, the build and render logs, licences and the publish package. Every file with its",
             "SHA-256 is in MANIFEST.json.", "",
             f"Owner input: {own['summary']}", ""]
    for e in owner_input.entries(Path(topic_dir) / "lessons" / lesson):
        lines.append(f"- {e.get('at', '')[:10]} {e['kind']}: {e['text']}")
    if skipped:
        lines += ["", "Not copied (too large, still listed): " + ", ".join(skipped)]
    (rec / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if copied:
        log(f"making-of: {lesson}-{lang}: {copied} file(s) -> {rec}")
    return rec
