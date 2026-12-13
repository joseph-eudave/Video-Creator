"""Pictures of real things for icon, icons, image and object beats: fetched once, cached in library/, licence kept.

- Icons come from Iconify (api.iconify.design), only from sets whose licence needs no credit and allows a
  monetised channel (MIT, Apache-2.0, ISC, CC0-1.0); each set's licence is read from the Iconify API when the
  set is first used and refused if it changed. A name that doesn't exist ("mdi:bitcoin-wallet") is replaced by
  Iconify's closest search hit in an allowed set.
- Photos come from Wikimedia Commons, only public domain, CC0 and CC BY files (CC BY gets a credit line on screen
  and in the description; CC BY-SA and anything else are skipped, see research/06-assets.md).
Every cached file has a "<file>.licence.json" next to it, and prepare() returns the licence records the build's
licence stage adds to licences.json. Offline, or when nothing fits, the beat is simply left out of the manifest
and the scene falls back to text.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable

UA = "Video-Creator/1.0 (local video pipeline)"
ICONIFY = "https://api.iconify.design"
COMMONS = "https://commons.wikimedia.org/w/api.php"
# preference order when searching; colour sets first, they read better at a glance
ICON_SETS = ["fluent-emoji-flat", "noto", "cryptocurrency-color", "simple-icons", "mdi", "tabler", "ph", "lucide",
             "material-symbols", "carbon", "icon-park-outline", "healthicons", "cryptocurrency"]
ICON_SPDX = {"MIT", "Apache-2.0", "ISC", "CC0-1.0"}
TRADEMARK_SETS = {"simple-icons", "cryptocurrency", "cryptocurrency-color"}
TRADEMARK_NOTE = ("brand or coin logo: CC0 artwork, but the mark belongs to its owner; shown only to name it, "
                  "no endorsement implied")

Get = Callable[[str], bytes]


def http_get(url: str, timeout: float = 25) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:      # noqa: S310 - fixed https hosts above
        return r.read()


def _write_json(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _read_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------------------------------------ icons
def split_name(name: str) -> tuple[str, str]:
    """'mdi:bank' -> ('mdi', 'bank'); 'bank' or 'Piggy Bank' -> ('', 'piggy-bank')."""
    n = str(name or "").strip().lower()
    prefix, _, icon = n.rpartition(":")
    icon = re.sub(r"[^a-z0-9]+", "-", icon).strip("-")
    return re.sub(r"[^a-z0-9-]", "", prefix), icon


def icon_set_licence(prefix: str, lib: Path, get: Get) -> dict | None:
    """The set's licence from Iconify, cached in library/icons/<set>/_set.json; None when not allowed."""
    if prefix not in ICON_SETS:
        return None
    f = lib / "icons" / prefix / "_set.json"
    info = _read_json(f)
    if not info:
        data = json.loads(get(f"{ICONIFY}/collections?prefixes={prefix}"))
        info = data.get(prefix) or {}
        if info:
            _write_json(f, {"name": info.get("name"), "license": info.get("license"), "palette": info.get("palette")})
            info = _read_json(f)
    lic = (info or {}).get("license") or {}
    return info if lic.get("spdx") in ICON_SPDX else None


def _fetch_svg(prefix: str, icon: str, get: Get) -> bytes | None:
    try:
        svg = get(f"{ICONIFY}/{prefix}/{icon}.svg")
    except Exception:                                   # noqa: BLE001 - 404 or offline: try the search
        return None
    return svg if svg.lstrip().startswith(b"<svg") else None


def search_icons(words: str, get: Get, first: str | None = None) -> list[str]:
    """Iconify search limited to the allowed sets, best set first (the asked-for set, then ICON_SETS order)."""
    q = re.sub(r"[^a-z0-9 ]+", " ", words.lower()).strip()
    if not q:
        return []
    try:
        data = json.loads(get(f"{ICONIFY}/search?query={urllib.parse.quote(q)}&limit=64&prefixes={','.join(ICON_SETS)}"))
    except Exception:                                   # noqa: BLE001
        return []
    want = set(q.split())
    order = ([first] if first in ICON_SETS else []) + [s for s in ICON_SETS if s != first]
    scored = []
    for h in data.get("icons", []):
        p, _, i = h.partition(":")
        shared = len(want & set(i.split("-")))
        if p in ICON_SETS and shared:                    # whole words only: "miner" never matches "adminer"
            extra = len(set(i.split("-")) - want)        # fewer unrelated words first: "bank" before "bank-transfer"
            scored.append((-shared, extra, order.index(p), h))
    return [h for *_, h in sorted(scored)]


def resolve_icon(name: str, lib: Path, get: Get = http_get, hint: str = "") -> dict | None:
    """{"name", "svg", "colour", "record"} for an icon id (cached), or the closest allowed icon; None if none."""
    prefix, icon = split_name(name)
    tries = [f"{prefix}:{icon}"] if prefix in ICON_SETS and icon else []
    index = _read_json(lib / "icons" / "_resolved.json") or {}
    if name in index and (lib / index[name]["svg"]).exists():
        return {**index[name], "svg": str(lib / index[name]["svg"])}
    single = sorted({w for w in icon.split("-") if len(w) > 2}, key=len, reverse=True)[:2] if "-" in icon else []
    for words in (icon.replace("-", " "), hint, *single):       # the phrase, the label, then its longest words
        tries += [h for h in search_icons(words, get, prefix) if h not in tries][:6] if words else []
        for t in tries:
            p, i = t.split(":", 1)
            got = _icon_file(p, i, lib, get)
            if got:
                index[name] = {**got, "svg": str(Path(got["svg"]).relative_to(lib))}
                _write_json(lib / "icons" / "_resolved.json", index)
                return got
        tries = []
    return None


def _icon_file(prefix: str, icon: str, lib: Path, get: Get) -> dict | None:
    try:
        info = icon_set_licence(prefix, lib, get)
    except Exception:                                   # noqa: BLE001 - offline: no icon, the scene shows text
        return None
    if not info:
        return None
    svg_path = lib / "icons" / prefix / f"{icon}.svg"
    if not svg_path.exists():
        svg = _fetch_svg(prefix, icon, get)
        if not svg:
            return None
        svg_path.parent.mkdir(parents=True, exist_ok=True)
        # Manim reads currentColor as black; white keeps a line icon recolourable in the scene
        svg_path.write_bytes(svg.replace(b"currentColor", b"#FFFFFF"))
    lic = info["license"]
    rec = {"path": str(svg_path), "licence": lic["spdx"], "commercial_ok": True, "engine": "iconify",
           "source_url": f"https://icon-sets.iconify.design/{prefix}/{icon}/",
           "licence_url": lic.get("url", ""), "set": info.get("name") or prefix}
    if prefix in TRADEMARK_SETS:
        rec["note"] = TRADEMARK_NOTE
    _write_json(Path(str(svg_path) + ".licence.json"), rec)
    return {"name": f"{prefix}:{icon}", "svg": str(svg_path), "colour": bool(info.get("palette")), "record": rec}


# ------------------------------------------------------------------------------------------------ photos
def commons_licence_ok(code: str, short: str = "") -> tuple[bool, bool]:
    """(allowed, needs credit) for a Commons file's machine licence code ("cc-by-2.0", "pd", "cc0", "cc-by-sa-4.0")."""
    c = str(code or "").lower().strip()
    s = str(short or "").lower()
    if c.startswith("cc0") or c.startswith("pd") or s.startswith("public domain") or c == "public domain":
        return True, False
    if re.fullmatch(r"cc-by-\d(\.\d)?(-\w+)?", c) and "-sa" not in c and "-nc" not in c and "-nd" not in c:
        return True, True
    return False, False


def _plain(html_text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", str(html_text or "")))).strip()


def resolve_image(query: str, lib: Path, get: Get = http_get) -> dict | None:
    """{"path", "credit", "record"} for the first Commons photo that fits the query and an allowed licence."""
    q = str(query or "").strip()[:120]
    if not q:
        return None
    index_f = lib / "images" / "commons" / "_queries.json"
    index = _read_json(index_f) or {}
    if q in index and (lib / index[q]["path"]).exists():
        e = index[q]
        return {**e, "path": str(lib / e["path"])}
    params = {"action": "query", "format": "json", "generator": "search", "gsrsearch": f"filetype:bitmap {q}",
              "gsrnamespace": "6", "gsrlimit": "20", "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime",
              "iiurlwidth": "1280", "iiextmetadatafilter": "LicenseShortName|License|Artist|Credit"}
    try:
        data = json.loads(get(f"{COMMONS}?{urllib.parse.urlencode(params)}"))
    except Exception:                                    # noqa: BLE001 - offline: text fallback
        return None
    pages = sorted((data.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    for pg in pages:
        ii = (pg.get("imageinfo") or [{}])[0]
        meta = {k: (v or {}).get("value", "") for k, v in (ii.get("extmetadata") or {}).items()}
        ok, credit = commons_licence_ok(meta.get("License"), meta.get("LicenseShortName"))
        if not ok or ii.get("mime") not in ("image/jpeg", "image/png") or int(ii.get("width", 0)) < 640:
            continue
        url = ii.get("thumburl") or ii.get("url")
        try:
            raw = get(url)
        except Exception:                                # noqa: BLE001
            continue
        ext = ".png" if ii.get("mime") == "image/png" else ".jpg"
        out = lib / "images" / "commons" / (hashlib.sha1(pg["title"].encode("utf-8")).hexdigest()[:14] + ext)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(raw)
        artist = _plain(meta.get("Artist"))[:60] or "unknown author"
        short = meta.get("LicenseShortName") or meta.get("License")
        line = f"{artist}, {short}, Wikimedia Commons" if credit else ""
        rec = {"path": str(out), "licence": short, "commercial_ok": True, "engine": "wikimedia-commons",
               "source_url": ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{pg['title']}",
               "title": pg["title"]}
        if credit:
            rec.update(attribution_required=True, credit_line=line)
        _write_json(Path(str(out) + ".licence.json"), rec)
        entry = {"path": str(out.relative_to(lib)), "credit": line, "record": rec}
        index[q] = entry
        _write_json(index_f, index)
        return {**entry, "path": str(out)}
    return None


# ------------------------------------------------------------------------------------------------ manifest
def wanted(script: dict) -> dict:
    """Icons and photos a script needs: {"icons": {name: hint}, "images": [query]} (beats, anchor, object faces)."""
    icons, images = {}, []
    beats = [s.get("visual") for s in script.get("segments", []) if isinstance(s.get("visual"), dict)]
    if isinstance(script.get("anchor"), dict):
        beats.append(script["anchor"])
    for b in beats:
        t = b.get("type")
        if t == "icon" and b.get("name"):
            icons.setdefault(str(b["name"]), str(b.get("label") or ""))
        elif t == "icons":
            labels = b.get("labels") or []
            for i, n in enumerate(b.get("names") or []):
                icons.setdefault(str(n), str(labels[i] if i < len(labels) else ""))
        elif t == "object" and b.get("icon"):
            icons.setdefault(str(b["icon"]), str(b.get("label") or ""))
        elif t == "image" and b.get("query") and b["query"] not in images:
            images.append(str(b["query"]))
    return {"icons": icons, "images": images}


def prepare(script: dict, lib: Path, get: Get = http_get, log=print) -> dict:
    """Fetch what the script needs; returns the manifest the scene reads (VC_ASSETS) and the licence records."""
    need = wanted(script)
    man = {"icons": {}, "images": {}, "records": [], "missing": []}
    for name, hint in need["icons"].items():
        got = resolve_icon(name, lib, get, hint)
        if got:
            man["icons"][name] = {"svg": got["svg"], "colour": got["colour"], "name": got["name"]}
            man["records"].append(got["record"])
            if got["name"] != name:
                log(f"assets: icon {name} -> {got['name']}")
        else:
            man["missing"].append(f"icon {name}")
    for q in need["images"]:
        got = resolve_image(q, lib, get)
        if got:
            man["images"][q] = {"path": got["path"], "credit": got.get("credit", "")}
            man["records"].append(got["record"])
        else:
            man["missing"].append(f"image {q!r}")
    for m in man["missing"]:
        log(f"assets: no {m} (offline or no allowed match); the scene shows text instead")
    seen, recs = set(), []
    for r in man["records"]:
        if r["path"] not in seen:
            seen.add(r["path"])
            recs.append(r)
    man["records"] = recs
    return man
