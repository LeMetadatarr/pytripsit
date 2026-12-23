"""Data cleaning utilities for TripSit JSON API responses."""
from __future__ import annotations

import json
import re
import unicodedata
from typing import Dict, List, Optional, Tuple


# a vulgar fraction, and the number before it
_FRACTION = re.compile(r"(\d?)([\u00bc-\u00be\u2150-\u215e])")
# a raised or lowered number after a number, which keeps its characters
_AFTER_DIGIT = re.compile(r"(?<=\d)([\u00b2\u00b3\u00b9\u2070\u2074-\u207b\u2080-\u208b]+)")


def clean_str(text: Optional[str]) -> str:
    """Normalise unicode, collapse whitespace, strip."""
    if not text:
        return ""
    # NFKC would turn "1½" into "11⁄2" and "10⁶" into "106"
    text = _FRACTION.sub(lambda m: (m[1] and m[1] + " ") + unicodedata.normalize("NFKC", m[2]).replace("\u2044", "/"),
                         str(text))
    parts = _AFTER_DIGIT.split(text)
    text = "".join(part if i % 2 else unicodedata.normalize("NFKC", part) for i, part in enumerate(parts))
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


_UNITS = {"second", "seconds", "minute", "minutes", "hour", "hours", "day", "days"}


# "minutes" as a word, or as a suffix of a number ("30min", "2h")
_HAS_UNIT = re.compile(r"(?<![a-z])(?:sec(?:ond)?|min(?:ute)?|hr|hour|day|week|wk|month|mth|mo"
                       r"|year|yr|ms|fortnight|night|half[- ]?li(?:fe|ves)|decade|semana)s?(?![a-z])"
                       r"|\d\s*(?:[smhdy](?![a-z])|w(?![a-z/]))", re.IGNORECASE)
# a number or range that a remark in brackets follows: "20-30 (IV: 10 seconds)"
_BEFORE_REMARK = re.compile(r"(~?\d+(?:\.\d+)?(?:\s*[-–]\s*\d+(?:\.\d+)?)?\+?)(\s*\(.*\))")


def raw_text(value: object) -> str:
    """A value as text: JSON for a list or a mapping, ``""`` for nothing."""
    if isinstance(value, (dict, list)):
        items = [v for k, v in value.items() if k != "_unit"] if isinstance(value, dict) else value
        return json.dumps(value, ensure_ascii=False) if any(map(raw_text, items)) else ""
    text = "" if value is None else clean_str(str(value))
    return "" if text.casefold() in _UNITS else text


def format_times(blob: object) -> Tuple[str, Dict[str, str]]:
    """Read a TripSit time: ``{'_unit': 'hours', 'value': '9-14'}``, or a value
    for each route, ``{'_unit': 'hours', 'Oral': '4-8', ...}``.

    Returns the time as text, which names the routes, and the ``{route: time}``
    mapping, empty when there are no routes. Another shape comes back as its
    raw text. A unit never comes without a number, and a value that names its own
    unit keeps its text.
    """
    if not isinstance(blob, dict) or any(isinstance(v, (dict, list)) for v in blob.values()):
        return raw_text(blob), {}
    unit = clean_str(blob.get("_unit"))

    def timed(value: object) -> str:
        text = raw_text(value)
        remark = _BEFORE_REMARK.fullmatch(text)
        # a bracket that only names a unit, "45 (min)", gives the unit of the number
        if unit and remark and (not _HAS_UNIT.search(remark[2])
                                or any(c.isdigit() for c in remark[2])):
            return f"{remark[1]} {unit}{remark[2]}"
        add = unit and any(c.isdigit() for c in text) and not _HAS_UNIT.search(text)
        return f"{text} {unit}" if add else text

    routes = {clean_str(k): timed(v) for k, v in blob.items()
              if k not in ("_unit", "value") and timed(v)}
    parts = [timed(blob.get("value"))] + [f"{route}: {time}" for route, time in routes.items()]
    return "; ".join(p for p in parts if p), routes
