"""Cross-reference helpers tying TripSit factsheets to the harm-reduction siblings.

TripSit slugs are the anchor that lets a substance row join up with
``pyerowid`` / ``pypsychonaut`` (PsychonautWiki) substance pages. Each drug
emits a flat ``extra`` dict whose keys are namespaced ``tripsit_*``.
"""
from __future__ import annotations

import re
import unicodedata
from typing import List, Optional

from pytripsit._clean import clean_str
from pytripsit.models import Drug

#: Cross-reference key prefixes. The sibling clients build no join key: apply
#: :func:`normalize_substance` to their names before you join on it.
XREF_NAMESPACES = ("tripsit", "erowid", "psychonautwiki")


_GREEK = {ord(letter): name for letter, name in zip(
    "αβγδεζηθικλμνξοπρστυφχψω",
    ("alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi "
     "omicron pi rho sigma tau upsilon phi chi psi omega").split())}


# The only sign groups that may open a name: +, - or ±, in brackets or not.
_SIGN_FORM = re.compile(r"(?:[(\[][+±-][)\]]-?|[+±]-?|-)\.?")


def normalize_substance(name: str) -> str:
    """Normalise a substance name into a cross-corpus join key.

    Case, white space and punctuation without meaning are dropped, so
    ``"2C-B"``, ``"2c b"`` and ``"2cb"`` give one key. Letters, digits, ``+``,
    ``±``, primes, a minus sign (at an end of the name, or alone as in ``(-)``)
    and the break between two numbers (``1,4`` is not ``14``) stay. A Greek
    letter is written as its name, so ``α-`` and ``alpha-`` agree. ``+/-``,
    ``+-`` and ``-/+`` are written ``±``. A name that opens with any other group
    of signs keeps all its characters, so that it matches only itself.
    """
    s = clean_str(name).casefold().translate(_GREEK)
    s = re.sub(r"[\u2010-\u2015\u2212]", "-", s)
    s = re.sub(r"[\u2019\u2032]", "'", s).replace("\u2033", "''")
    s = re.sub(r"(?<=\d)[^\w+'±]+(?=\d)", "\0", s)
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"\+/?-|-/?\+", "±", s)  # the racemate
    lead = re.match(r"(?:[^\w\0]|_)*", s)[0]
    signed = any(c in "+-±" or unicodedata.category(c) in ("Sm", "Pd") for c in lead)
    if signed and not _SIGN_FORM.fullmatch(lead):
        return s
    last = len(s) - 1
    return "".join(
        c for i, c in enumerate(s)
        if c.isalnum() or c in "+±'\0"
        or (c == "-" and (i in (0, last)
                          or not (s[i - 1].isalnum() or s[i + 1].isalnum())))
    ).replace("\0", ",")


def id_from_url(url: str) -> Optional[str]:
    """Extract a TripSit drug slug from a tripsit.me factsheet/combo URL.

    Handles ``…/factsheet/<slug>`` and ``…?drug=<slug>`` shapes.
    """
    if not url:
        return None
    m = re.search(r"/factsheet/([^/?#]+)", url)
    if m:
        return m.group(1)
    m = re.search(r"[?&]drug=([^&#]+)", url)
    return m.group(1) if m else None


def xref_keys(drug: Drug) -> List[str]:
    """Normalised join keys for a drug (slug + pretty name + aliases).

    Use these to match a TripSit factsheet against substance names in the
    sibling corpora.
    """
    keys: List[str] = []
    seen = set()
    for name in drug.all_names():
        key = normalize_substance(name)
        if key and key not in seen:
            seen.add(key)
            keys.append(key)
    return keys


def drug_to_extra(drug: Drug) -> dict:
    """Convert a :class:`Drug` to a flat ``extra`` dict of ``tripsit_*`` keys.

    Keys written:

    - ``tripsit_slug`` — TripSit factsheet slug (the cross-link anchor)
    - ``tripsit_name`` — pretty name
    - ``tripsit_categories`` — comma-joined category list
    - ``tripsit_aliases`` — comma-joined alias list
    - ``tripsit_xref`` — comma-joined normalised join keys (for siblings)
    - ``tripsit_roas`` — comma-joined routes of administration
    - ``tripsit_duration`` / ``tripsit_onset`` / ``tripsit_after_effects``
    - ``tripsit_url`` — canonical factsheet URL
    """
    extra: dict = {
        "tripsit_slug": drug.slug,
        "tripsit_url": factsheet_url(drug.slug),
    }
    if drug.pretty_name:
        extra["tripsit_name"] = drug.pretty_name
    if drug.categories:
        extra["tripsit_categories"] = ", ".join(drug.categories)
    if drug.aliases:
        extra["tripsit_aliases"] = ", ".join(drug.aliases)
    keys = xref_keys(drug)
    if keys:
        extra["tripsit_xref"] = ", ".join(keys)
    if drug.roas:
        extra["tripsit_roas"] = ", ".join(drug.roas)
    if drug.duration:
        extra["tripsit_duration"] = drug.duration
    if drug.onset:
        extra["tripsit_onset"] = drug.onset
    if drug.after_effects:
        extra["tripsit_after_effects"] = drug.after_effects
    return extra


def factsheet_url(slug: str) -> str:
    """Canonical TripSit factsheet URL for a slug."""
    return f"https://drugs.tripsit.me/{slug}"
