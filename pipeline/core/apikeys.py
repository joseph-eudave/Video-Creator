"""Cloud AI API keys for this PC: data/secrets/api-keys.json (git-ignored, never in pipeline.json or a log).

An environment variable wins over the file (ANTHROPIC_API_KEY, OPENAI_API_KEY, ...). The GUI only ever gets the
last four characters back; a key is written here and read by brain/llm.py, nowhere else."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "data" / "secrets" / "api-keys.json"
PROVIDERS = ("anthropic", "openai", "openrouter", "gemini", "groq", "deepseek", "mistral", "custom")
ENV = {p: f"{p.upper()}_API_KEY" for p in PROVIDERS}
ENV["custom"] = "VC_CLOUD_API_KEY"
_KEY = re.compile(r"[\x21-\x7e]{8,400}")                       # printable, no spaces: what API keys look like


def _load() -> dict:
    try:
        data = json.loads(FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def get(provider: str) -> str | None:
    return os.environ.get(ENV.get(provider, "")) or _load().get(provider) or None


def source(provider: str) -> str | None:
    """'env', 'saved' or None: where the key for this provider comes from."""
    if os.environ.get(ENV.get(provider, "")):
        return "env"
    return "saved" if _load().get(provider) else None


def masked(provider: str) -> str:
    k = get(provider)
    return f"••••{k[-4:]}" if k else ""


def put(provider: str, key: str | None) -> None:
    """Save (or with an empty key, forget) this provider's key."""
    if provider not in PROVIDERS:
        raise ValueError("unknown cloud provider")
    key = (key or "").strip()
    if key and not _KEY.fullmatch(key):
        raise ValueError("that does not look like an API key (no spaces; 8 to 400 characters)")
    data = _load()
    if key:
        data[provider] = key
    else:
        data.pop(provider, None)
    FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(FILE)
