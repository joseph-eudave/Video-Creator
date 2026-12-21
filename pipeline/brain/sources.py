"""Article, web page or PDF -> source text for a topic (`vc new --from <url|file>`, `vc source <url|file>`).

The owner gives a URL, a PDF or a text/Markdown file; its main text becomes the reference the planner splits into
lessons and the writer and fact-checker teach from. The narration is always our own words: the prompts say so,
and the source is credited in each script's sources (video description).

  web page   trafilatura (Apache-2.0, 2.x): main text without menus, ads and comments; title from its metadata
  PDF        pypdf (BSD-3-Clause): text of each page (scanned PDFs have none: say so and stop)
  .txt/.md   read as it is

Open source first: trafilatura is the maintained extractor the report suggested (newspaper4k and readability-lxml
are older and weaker in its benchmark); pypdf is pure Python, so no Poppler install on Windows.
The text is untrusted (anyone can write a web page): prompts carry it fenced as data, and the brain never gets
tools (brain/llm.py), so a page that "asks" for something can at worst bend the script, which the owner reviews.
"""

from __future__ import annotations

import hashlib
import re
import urllib.request
from pathlib import Path

MAX_CHARS = 12000           # what the planner and writer see (about 3k tokens); the rest is cut at a paragraph
MIN_CHARS = 200             # less than this is not an article (a paywall, a cookie wall, a scanned PDF)
MAX_BYTES = 25 * 1024 * 1024
UA = "Mozilla/5.0 (compatible; video-creator source reader)"


class SourceError(ValueError):
    pass


def is_url(ref: str) -> bool:
    return bool(re.match(r"https?://[^\s/]+", str(ref).strip(), re.I))


def fetch(url: str, timeout: float = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/pdf;q=0.9,*/*;q=0.5"})
    with urllib.request.urlopen(req, timeout=timeout) as r:                       # noqa: S310 - http(s) only
        data = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise SourceError(f"{url}: larger than {MAX_BYTES // 2**20} MB")
    return data


def tidy(text: str, line_paragraphs: bool = False) -> str:
    """One blank line between paragraphs, single spaces, no hyphen breaks left by PDF line ends and no
    reference marks like [1]. line_paragraphs: every line is a paragraph (trafilatura); else lines are wrapped
    text and a blank line ends a paragraph (PDF, text files)."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00ad", "")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    text = re.sub(r"\[(\d{1,3}|citation needed|note \d+)\]", "", text)
    paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n" if line_paragraphs else r"\n\s*\n", text)]
    return "\n\n".join(p for p in paras if p)


def clip(text: str, limit: int = MAX_CHARS) -> tuple[str, bool]:
    """At most `limit` characters, cut at the last paragraph (else sentence) end before it."""
    if len(text) <= limit:
        return text, False
    cut = text[:limit]
    at = cut.rfind("\n\n")
    if at < limit * 0.6:
        at = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
        at = at + 1 if at > 0 else limit
    return cut[:at].rstrip(), True


def from_html(html: bytes | str, url: str = "") -> tuple[str, str]:
    import warnings
    warnings.filterwarnings("ignore", message=".*SOCKS support.*")       # urllib3's optional extra, unused here
    try:
        import trafilatura
    except ImportError as e:
        raise SourceError("reading web pages needs trafilatura: pip install trafilatura") from e
    doc = html.decode("utf-8", errors="replace") if isinstance(html, bytes) else html
    text = trafilatura.extract(doc, url=url or None, output_format="txt", include_comments=False,
                               include_tables=True, favor_precision=True) or ""
    meta = trafilatura.extract_metadata(doc, default_url=url or None)
    return (getattr(meta, "title", None) or "").strip(), text


def from_pdf(data: bytes) -> tuple[str, str]:
    try:
        from pypdf import PdfReader
    except ImportError as e:
        raise SourceError("reading PDFs needs pypdf: pip install pypdf") from e
    import io
    try:
        rd = PdfReader(io.BytesIO(data))
        if rd.is_encrypted:
            rd.decrypt("")
        pages = [(p.extract_text() or "") for p in rd.pages]
    except Exception as e:                                                       # noqa: BLE001 - say what failed
        raise SourceError(f"could not read the PDF ({e})") from e
    title = str((rd.metadata or {}).get("/Title") or "").strip() if rd.metadata else ""
    return title, "\n\n".join(pages)


def load(ref: str, get=fetch, limit: int = MAX_CHARS) -> dict:
    """{"kind", "ref", "title", "text", "chars", "truncated", "sha1"} for a URL or a local file. SourceError when
    there is no usable text (a paywall, a scanned PDF, a missing file)."""
    ref = str(ref).strip().strip('"')
    if is_url(ref):
        try:
            data = get(ref)
        except SourceError:
            raise
        except Exception as e:                                                   # noqa: BLE001
            raise SourceError(f"could not fetch {ref} ({e})") from e
        kind = "pdf" if data[:5] == b"%PDF-" else "url"
        title, text = from_pdf(data) if kind == "pdf" else from_html(data, ref)
    else:
        p = Path(ref).expanduser()
        if not p.is_file():
            raise SourceError(f"no such file: {p}")
        if p.stat().st_size > MAX_BYTES:
            raise SourceError(f"{p.name}: larger than {MAX_BYTES // 2**20} MB")
        data = p.read_bytes()
        if data[:5] == b"%PDF-":
            kind, (title, text) = "pdf", from_pdf(data)
        elif p.suffix.lower() in (".html", ".htm"):
            kind, (title, text) = "html", from_html(data)
        elif p.suffix.lower() in (".txt", ".md", ".markdown", ""):
            kind, title, text = "text", "", data.decode("utf-8-sig", errors="replace")
        else:
            raise SourceError(f"{p.name}: give a web address, a PDF, an HTML page or a .txt/.md file")
        ref = str(p.resolve())
    text = tidy(text, line_paragraphs=kind in ("url", "html"))
    if len(text) < MIN_CHARS:
        why = "a scanned PDF has no text layer; OCR it first" if kind == "pdf" else \
            "the page may be behind a paywall, a login or a cookie wall; save it as PDF or text and use that"
        raise SourceError(f"found only {len(text)} characters of text in {ref} ({why})")
    if not title:
        first = text.split("\n\n", 1)[0]
        title = first if len(first) <= 120 else (Path(ref).stem if not is_url(ref) else first[:80])
    full = len(text)
    text, cut = clip(text, limit)
    return {"kind": kind, "ref": ref, "title": title[:200], "text": text, "chars": full, "truncated": cut,
            "sha1": hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]}


def meta(src: dict) -> dict:
    """What topic.json keeps about the source (the text itself goes to source.txt beside it)."""
    return {k: src[k] for k in ("kind", "ref", "title", "chars", "truncated", "sha1")}


def credits(src: dict) -> list[str]:
    """Every address a script's sources must carry: all pages of a web search (kind "web"), else credit()."""
    if src.get("kind") == "web" and src.get("pages"):
        return [p["url"] for p in src["pages"]]
    return [credit(src)]


def credit(src: dict) -> str:
    """The line each script's sources gets: the address, or the title for a local file."""
    return src["ref"] if is_url(src["ref"]) else src.get("title") or Path(src["ref"]).name
