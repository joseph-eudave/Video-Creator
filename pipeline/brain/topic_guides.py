"""Topic guides: one Markdown file per kind of topic in config/topic-guides/<id>.md (music, investing, cars...).

The planner and writer read the topic's guide instead of a fixed "this channel is about music" rule, so a video
about bitcoin is planned as money and technology, not as a waveform. The owner edits guides in the GUI (Topic
guides) or by hand; the brain can draft a new one from a few words ("Roman history"), which is only saved when
the owner clicks Save. A guide is plain Markdown; the lines the pipeline reads on its own are "Audience: ..." and
"3D style: toon|flat" (the look of 3D assembly beats, engines/assembly_spec.py).
"""

from __future__ import annotations

import re
import time
from pathlib import Path

from core import config

DIR = config.ROOT / "config" / "topic-guides"
KEPT = config.ROOT / ".zwork" / "topic-guides-kept"          # earlier versions, set aside on every save
DEFAULT = "general"
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")

# Words that point a topic at a guide (lower case, accents removed). First match wins; nothing -> DEFAULT.
KEYWORDS = {
    "music": ["chord", "acorde", "scale", "escala", "piano", "keyboard", "teclado", "guitar", "guitarra", "melody",
              "melodia", "harmony", "armonia", "rhythm", "ritmo", "note", "nota", "octave", "octava", "interval",
              "intervalo", "inversion de acorde", "chord inversion", "song", "cancion", "synth", "sintetizador"],
    "audio-engineering": ["compressor", "compresor", "eq ", "equalizer", "ecualizador", "reverb", "mixing", "mezcla",
                          "mastering", "microphone", "microfono", "decibel", "sample rate", "muestreo", "lufs",
                          "filter", "filtro", "audio"],
    "investing": ["invest", "inversion", "stock", "accion", "bolsa", "etf", "fund", "fondo", "dividend", "dividendo",
                  "portfolio", "cartera", "interes compuesto", "compound interest", "savings", "ahorro", "retire",
                  "jubilacion", "bitcoin", "crypto", "cripto", "ethereum", "blockchain"],
    "economy": ["economy", "economia", "inflation", "inflacion", "money", "dinero", "bank", "banco", "tax", "impuesto",
                "gdp", "pib", "trade", "comercio", "market", "mercado", "debt", "deuda", "recession", "recesion"],
    "cars": ["car ", "cars ", "coche", "carro", "auto ", "autos ", "engine", "motor", "turbo", "piston", "gearbox", "transmision",
             "brake", "freno", "electric vehicle", "vehiculo", "tesla", "horsepower", "caballos de fuerza"],
    "history": ["history", "historia", "war", "guerra", "empire", "imperio", "roman", "romano", "ancient", "antigua",
                "medieval", "revolution", "revolucion", "king", "rey", "century", "siglo", "dynasty", "dinastia"],
}


def _plain(text: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower()
    return " " + re.sub(r"[^a-z0-9]+", " ", t).strip() + " "


def _hits(words: list[str], plain_text: str) -> int:
    """How many of the words start a word in the text ("invest" matches "investing", "car" not "cartera")."""
    return sum(1 for w in words if (_plain(w) if w.endswith(" ") else _plain(w).rstrip()) in plain_text)


def path(gid: str) -> Path:
    if not ID_RE.match(str(gid or "")):
        raise ValueError(f"guide id {gid!r}: use lower-case letters, digits and dashes")
    return DIR / f"{gid}.md"


def name_of(text: str, gid: str) -> str:
    m = re.search(r"^#\s+(.+)$", text, re.M)
    return m.group(1).strip() if m else gid


def audience(text: str) -> str | None:
    m = re.search(r"^Audience:\s*(.+)$", text or "", re.M | re.I)
    return m.group(1).strip() if m else None


def assembly_style(text: str) -> str | None:
    """"3D style: toon" or "flat" from a guide (toon: cel bands and black outlines; flat: soft, thin grey lines)."""
    m = re.search(r"^3D style:\s*(toon|flat)\b", text or "", re.M | re.I)
    return m.group(1).lower() if m else None


def list_guides(folder: Path | None = None) -> list[dict]:
    folder = folder or DIR
    out = []
    for f in sorted(folder.glob("*.md")) if folder.is_dir() else []:
        if f.stem.startswith("_") or not ID_RE.match(f.stem):
            continue
        text = f.read_text(encoding="utf-8-sig")
        out.append({"id": f.stem, "name": name_of(text, f.stem), "audience": audience(text)})
    return out


def load(gid: str | None, folder: Path | None = None) -> str:
    """The guide's text; the general guide when gid is empty or unknown; "" when there are no guides at all."""
    folder = folder or DIR
    for g in (gid, DEFAULT):
        if g and ID_RE.match(g) and (folder / f"{g}.md").exists():
            return (folder / f"{g}.md").read_text(encoding="utf-8-sig")
    return ""


def template(folder: Path | None = None) -> str:
    f = (folder or DIR) / "_template.md"
    return f.read_text(encoding="utf-8-sig") if f.exists() else "# Guide name\n\nAudience: \n"


def pick(text: str, folder: Path | None = None) -> str:
    """The guide a topic most likely belongs to, from its words; DEFAULT when nothing matches."""
    have = {g["id"] for g in list_guides(folder)}
    t = _plain(text)
    best, score = DEFAULT, 0
    for gid, words in KEYWORDS.items():
        if gid not in have:
            continue
        n = _hits(words, t)
        if n > score:
            best, score = gid, n
    return best if best in have or not have else (DEFAULT if DEFAULT in have else next(iter(have)))


def save(gid: str, text: str, folder: Path | None = None, kept: Path | None = None) -> Path:
    """Write a guide. An existing one is copied to .zwork/topic-guides-kept/ first, so an edit is never lost."""
    folder, kept = folder or DIR, kept or KEPT
    text = str(text or "").replace("\r\n", "\n").strip() + "\n"
    if len(text) > 20000:
        raise ValueError("guide is over 20,000 characters")
    if not text.lstrip().startswith("#"):
        raise ValueError("a guide starts with a '# Name' line")
    p = folder / path(gid).name
    folder.mkdir(parents=True, exist_ok=True)
    if p.exists():
        if p.read_text(encoding="utf-8-sig") == text:
            return p
        kept.mkdir(parents=True, exist_ok=True)
        (kept / f"{gid}-{time.strftime('%Y%m%d-%H%M%S')}.md").write_text(p.read_text(encoding="utf-8-sig"), encoding="utf-8")
    p.write_text(text, encoding="utf-8")
    return p


def prompt_block(text: str) -> str:
    """How a guide reaches the planner and writer prompts."""
    if not text.strip():
        return ""
    return ("TOPIC GUIDE (the owner's rules for this kind of topic; follow them, they override the generic examples "
            "below):\n" + text.strip())


def draft_prompt(subject: str, example: str) -> str:
    return f"""Draft a topic guide for short explainer videos about: {subject}

A topic guide tells the script writer how to treat this kind of topic: who watches, the tone, which analogies fit,
which pictures to show, which sources to trust and what to avoid. Stay on this subject: never borrow analogies
from music or audio unless the subject is music or audio. Write in English, short bullet points, like this example:

{example}

Return JSON: {{"id": "kebab-case id, max 3 words", "markdown": "the whole guide in Markdown, starting with '# Name' and an 'Audience:' line"}}"""


def draft(cfg: dict, subject: str, log=print) -> dict:
    """Ask the brain for a new guide. Nothing is written: the GUI shows it for the owner to edit and save."""
    from . import schemas
    from .llm import Brain
    subject = str(subject or "").strip()[:200]
    if not subject:
        raise ValueError("say what the guide is about, e.g. 'Roman history'")
    brain = Brain(cfg, "planner", log)
    res = brain.ask_json(draft_prompt(subject, load("investing") or template()),
                         "You write guidelines for a video script writer. Reply with one JSON object and nothing else.",
                         schemas.TOPIC_GUIDE)
    gid = re.sub(r"[^a-z0-9]+", "-", _plain(res.get("id") or subject).strip()).strip("-")[:40] or "new-guide"
    md = str(res.get("markdown") or "").strip()
    if not md.startswith("#"):
        md = f"# {subject[:60]}\n\n" + md
    return {"id": gid, "markdown": md + "\n", "by": brain.used}
