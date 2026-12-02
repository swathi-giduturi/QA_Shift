"""Tolerant JSON extraction for model output.

Real models often wrap the JSON they were asked for in a code fence, add a sentence before or
after it, or (in JSON mode) pad it with whitespace. `extract_json_object` finds the first
complete JSON object in such text. The demo model always returns bare JSON, so this changes
nothing for it.

The tutor classifier does not use this: its contract is "only JSON, or 502", and Lab 5 tests it.
"""

from __future__ import annotations

import json
from typing import Any

_decoder = json.JSONDecoder()


def extract_json_object(text: str) -> dict[str, Any] | None:
    """Return the first JSON object found in `text`, or None if there is none.

    Tries the whole text first, then every "{" in turn, decoding one complete object from
    there (so trailing prose or a closing code fence is ignored)."""
    stripped = text.strip()
    try:
        data = json.loads(stripped)
        if isinstance(data, dict):
            return data
    except json.JSONDecodeError:
        pass
    start = stripped.find("{")
    while start != -1:
        try:
            data, _ = _decoder.raw_decode(stripped, start)
        except json.JSONDecodeError:
            start = stripped.find("{", start + 1)
            continue
        if isinstance(data, dict):
            return data
        start = stripped.find("{", start + 1)
    return None


def salvage_objects(text: str, key: str) -> list[dict[str, Any]]:
    """Every complete JSON object in `text` that has `key`, in order, skipping objects nested in
    one already taken. Used to keep the complete items of a reply that was cut off (for
    example a long list that hit the token limit)."""
    found: list[dict[str, Any]] = []
    pos = text.find("{")
    while pos != -1:
        try:
            data, end = _decoder.raw_decode(text, pos)
        except json.JSONDecodeError:
            pos = text.find("{", pos + 1)
            continue
        if isinstance(data, dict) and key in data:
            found.append(data)
            pos = text.find("{", end)
        else:
            pos = text.find("{", pos + 1)
    return found
