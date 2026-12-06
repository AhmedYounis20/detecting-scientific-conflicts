"""Shared loading and JSON checks for the runner and the scorer."""

from __future__ import annotations

import json

from src.config import ABSTRACT_DIR, CONFLICT_TYPES, GOLD_DIR, OUTPUT_KEYS, PAIR_ID_PREFIX

GOLD_STEMS = ("pair1", "pair2", "pair3")


def load_gold_pairs() -> list[dict]:
    """Load pair1, pair2, and pair3, and attach the two abstract files."""
    pairs = []
    seen = set()
    for stem in GOLD_STEMS:
        path = GOLD_DIR / f"{stem}.json"
        if not path.exists():
            raise RuntimeError(f"Missing gold file {path}")
        gold = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(gold, dict):
            raise RuntimeError(f"{path.name} is not a JSON object")
        pair_id = gold.get("pair_id")
        if not isinstance(pair_id, str) or not pair_id.startswith(f"{PAIR_ID_PREFIX}-"):
            raise RuntimeError(
                f"{path.name} pair_id must start with {PAIR_ID_PREFIX!r}-. "
                "Update src/config.py and the gold files together."
            )
        if pair_id in seen:
            raise RuntimeError(f"Duplicate pair_id {pair_id}")
        seen.add(pair_id)
        if gold.get("conflict_type") not in CONFLICT_TYPES:
            raise RuntimeError(f"{pair_id} conflict_type is not one of the six allowed labels")
        abstract_a = ABSTRACT_DIR / f"{stem}_a.txt"
        abstract_b = ABSTRACT_DIR / f"{stem}_b.txt"
        if not abstract_a.exists() or not abstract_b.exists():
            raise RuntimeError(f"Missing abstract for {stem}")
        gold["_stem"] = stem
        gold["_abstract_a"] = abstract_a.read_text(encoding="utf-8")
        gold["_abstract_b"] = abstract_b.read_text(encoding="utf-8")
        pairs.append(gold)
    return pairs


def extract_json(text: str) -> dict:
    """Pull one JSON object out of a model reply and check the three fields."""
    cleaned = text.strip().replace("\r\n", "\n")
    fence = cleaned.find("```")
    if fence != -1:
        cleaned = cleaned[fence + 3 :]
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
        close = cleaned.rfind("```")
        if close != -1:
            cleaned = cleaned[:close]
    start = cleaned.find("{")
    if start == -1:
        raise ValueError("No JSON object in the model reply")
    try:
        payload, _end = json.JSONDecoder().raw_decode(cleaned[start:])
    except json.JSONDecodeError as exc:
        raise ValueError(f"Model reply is not valid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError("Model JSON was not an object")
    normalized = {}
    for key in OUTPUT_KEYS:
        value = payload.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} must be a non-empty string")
        normalized[key] = value.strip()
    if normalized["conflict_type"] not in CONFLICT_TYPES:
        raise ValueError(f"conflict_type {normalized['conflict_type']!r} is not an allowed label")
    return normalized
