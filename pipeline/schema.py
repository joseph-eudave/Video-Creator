"""A small JSON-Schema subset: enough for the stage contracts, no dependencies.

Supported: type, required, properties, additionalProperties, items, enum,
pattern, minimum, maximum, minItems, uniqueBy (our own duplicate-key check).
Anything else in a schema file is ignored rather than silently trusted.
"""

from __future__ import annotations

import json
import os
import re

TYPES = {
    "object": dict, "array": list, "string": str,
    "number": (int, float), "integer": int, "boolean": bool, "null": type(None),
}


def _type_ok(value, expected: str) -> bool:
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    py = TYPES.get(expected)
    return isinstance(value, py) if py else True


def _walk(value, schema: dict, path: str, errors: list[str]) -> None:
    expected = schema.get("type")
    if expected and not _type_ok(value, expected):
        errors.append(f"{path}: expected {expected}, got {type(value).__name__}")
        return
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}: missing required property {key!r}")
        props = schema.get("properties", {})
        for key, sub in props.items():
            if key in value:
                _walk(value[key], sub, f"{path}.{key}", errors)
        if schema.get("additionalProperties") is False:
            extra = [k for k in value if k not in props]
            if extra:
                errors.append(f"{path}: unexpected properties {extra}")
        unique_by = schema.get("uniqueBy")
        if unique_by and isinstance(value, dict):
            seen, dupes = set(), []
            for item in value.get(unique_by, []) if isinstance(value.get(unique_by), list) else []:
                key = item.get(unique_by) if isinstance(item, dict) else None
                if key in seen:
                    dupes.append(key)
                seen.add(key)
            if dupes:
                errors.append(f"{path}: duplicate {unique_by} values {dupes}")
    elif isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errors.append(f"{path}: needs at least {schema['minItems']} items")
        unique_by = schema.get("uniqueBy")
        if unique_by:
            seen, dupes = set(), []
            for item in value:
                key = item.get(unique_by) if isinstance(item, dict) else None
                if key in seen:
                    dupes.append(key)
                seen.add(key)
            if dupes:
                errors.append(f"{path}: duplicate {unique_by} values {dupes}")
        item_schema = schema.get("items")
        if item_schema:
            for i, item in enumerate(value):
                _walk(item, item_schema, f"{path}[{i}]", errors)
    else:
        if "enum" in schema and value not in schema["enum"]:
            errors.append(f"{path}: {value!r} not in {schema['enum']}")
        if "pattern" in schema and isinstance(value, str):
            if not re.search(schema["pattern"], value):
                errors.append(f"{path}: {value!r} does not match {schema['pattern']}")
        if "minimum" in schema and isinstance(value, (int, float)) and value < schema["minimum"]:
            errors.append(f"{path}: {value} below minimum {schema['minimum']}")
        if "maximum" in schema and isinstance(value, (int, float)) and value > schema["maximum"]:
            errors.append(f"{path}: {value} above maximum {schema['maximum']}")


def validate(document, schema: dict, name: str = "document") -> list[str]:
    errors: list[str] = []
    _walk(document, schema, name, errors)
    return errors


def load(path: str) -> dict:
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def validate_file(document_path: str, schema_path: str) -> list[str]:
    if not os.path.exists(document_path):
        return [f"{document_path}: file not found"]
    return validate(load(document_path), load(schema_path), os.path.basename(document_path))
