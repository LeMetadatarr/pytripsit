"""Data cleaning utilities for TripSit JSON API responses."""
from __future__ import annotations

import re
import unicodedata
from typing import List, Optional


def clean_str(text: Optional[str]) -> str:
    """Normalise unicode, collapse whitespace, strip."""
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", str(text))
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def clean_or_none(text: Optional[str]) -> Optional[str]:
    """Like :func:`clean_str` but returns None for empty / placeholder values."""
    val = clean_str(text)
    if not val or val.lower() in ("none", "n/a", "-", "unknown"):
        return None
    return val


def dedupe(items: Optional[List[str]]) -> List[str]:
    """Clean, drop empties, de-duplicate (case-insensitive) preserving order."""
    if not items:
        return []
    seen: set = set()
    out: List[str] = []
    for raw in items:
        val = clean_str(raw)
        if not val:
            continue
        low = val.lower()
        if low in seen:
            continue
        seen.add(low)
        out.append(val)
    return out


def slugify(text: str) -> str:
    """Lower-case, collapse non-alphanumerics to nothing (TripSit slug style).

    TripSit slugs strip punctuation/whitespace but keep some characters such as
    commas (``1,4-butanediol``); this is a *normaliser* for matching aliases,
    not a reproduction of TripSit's exact slugs. Use it to compare user input
    against known slugs/aliases.
    """
    return re.sub(r"[\s]+", "", clean_str(text).lower())


def squash(text: str) -> str:
    """Lower-case and drop punctuation and white space. Letters of any script stay."""
    return re.sub(r"[\W_]+", "", clean_str(text).casefold())


def format_unit(blob: Optional[dict]) -> str:
    """Render a ``{'_unit': 'hours', 'value': '9-14'}`` blob as ``"9-14 hours"``."""
    if not isinstance(blob, dict):
        return ""
    value = clean_str(blob.get("value"))
    unit = clean_str(blob.get("_unit"))
    if value and unit:
        return f"{value} {unit}"
    return value or unit
