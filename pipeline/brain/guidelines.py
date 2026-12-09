"""Read the machine-readable header of config/scripting-guidelines.md.

The header is YAML in flow style. To keep the pipeline dependency-free this parses the
subset it uses: `key: value` lines, values that are quoted or bare scalars, [lists] and
{maps}, spread over several lines, with # comments.
"""

from __future__ import annotations

import re
from pathlib import Path

_TOKEN = re.compile(r'\s*(?:("(?:[^"\\]|\\.)*")|(\'(?:[^\']|\'\')*\')|([\[\]{},:])|([^\[\]{},:"\']+))')


def _strip_comment(line: str) -> str:
    out, q = [], None
    for i, ch in enumerate(line):
        if q:
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch == "#" and (i == 0 or line[i - 1].isspace()):
            break
        out.append(ch)
    return "".join(out).rstrip()


def _scalar(s: str):
    s = s.strip()
    if s in ("true", "True"):
        return True
    if s in ("false", "False"):
        return False
    if s in ("null", "~", ""):
        return None
    try:
        return int(s)
    except ValueError:
        pass
    try:
        return float(s)
    except ValueError:
        return s


def _parse_flow(text: str):
    toks = []
    pos = 0
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m or m.end() == pos:
            break
        pos = m.end()
        dq, sq, punct, bare = m.groups()
        if dq is not None:
            toks.append(("s", dq[1:-1].replace('\\"', '"').replace("\\\\", "\\")))
        elif sq is not None:
            toks.append(("s", sq[1:-1].replace("''", "'")))
        elif punct:
            toks.append(("p", punct))
        elif bare.strip():
            toks.append(("b", bare.strip()))
    i = 0

    def value():
        nonlocal i
        kind, v = toks[i]
        if kind == "p" and v == "[":
            i += 1
            items = []
            while not (toks[i] == ("p", "]")):
                items.append(value())
                if toks[i] == ("p", ","):
                    i += 1
            i += 1
            return items
        if kind == "p" and v == "{":
            i += 1
            d = {}
            while not (toks[i] == ("p", "}")):
                k = value()
                assert toks[i] == ("p", ":"), f"expected ':' in map near {k!r}"
                i += 1
                d[str(k)] = value()
                if toks[i] == ("p", ","):
                    i += 1
            i += 1
            return d
        i += 1
        return v if kind == "s" else _scalar(v)

    return value() if toks else None


def _balanced(text: str) -> bool:
    depth, q = 0, None
    for ch in text:
        if q:
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
    return depth == 0


def load(path: Path) -> dict:
    text = Path(path).read_text(encoding="utf-8-sig")
    m = re.match(r"---\s*\n(.*?)\n---", text, re.S)
    if not m:
        return {}
    out, key, buf, block = {}, None, "", None

    def flush():
        if key is None:
            return
        text = "{" + ", ".join(block) + "}" if block else buf
        out[key] = _parse_flow(text) if text.strip() else None

    for raw in m.group(1).splitlines():
        line = _strip_comment(raw)
        if not line.strip():
            continue
        km = re.match(r"^([A-Za-z_][\w-]*):(.*)$", line)
        if km and not raw.startswith((" ", "\t")):
            flush()
            key, buf, block = km.group(1), km.group(2), None
            continue
        sub = re.match(r"^\s+([A-Za-z_][\w-]*):(.*)$", line)
        if sub and not buf.strip() and (block is not None or True) and _balanced(" ".join(block or [])):
            block = (block or []) + [line.strip()]
        elif block:
            block[-1] += " " + line.strip()
        else:
            buf += " " + line.strip()
    flush()
    return out
