"""Content-hash cache. A stage is fresh when the hash of its inputs and parameters
matches the stamp it wrote last time and every output still has the hash it had."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def file_hash(path: Path) -> str:
    path = Path(path)
    if not path.exists():
        return "absent"
    h = hashlib.sha256()
    if path.is_dir():
        for f in sorted(p for p in path.rglob("*") if p.is_file()):
            h.update(str(f.relative_to(path)).encode())
            h.update(file_hash(f).encode())
    else:
        with open(path, "rb") as fh:
            for block in iter(lambda: fh.read(1 << 20), b""):
                h.update(block)
    return h.hexdigest()[:16]


def key(stage: str, params: dict, inputs: list[Path]) -> str:
    parts = [stage, json.dumps(params, sort_keys=True, ensure_ascii=False, default=str)]
    parts += [f"{Path(p).name}:{file_hash(p)}" for p in inputs]
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:16]


class Stamp:
    def __init__(self, path: Path):
        self.path = Path(path)

    def fresh(self, k: str, outputs: list[Path]) -> bool:
        if not self.path.exists():
            return False
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return False
        if data.get("key") != k:
            return False
        stored = data.get("outputs", {})
        return all(Path(o).exists() and stored.get(str(o)) == file_hash(o) for o in outputs)

    def write(self, k: str, outputs: list[Path], info: dict | None = None) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {"key": k, "outputs": {str(o): file_hash(o) for o in outputs}, "info": info or {}}
        self.path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
