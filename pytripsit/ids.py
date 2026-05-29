"""Cross-reference helpers tying TripSit factsheets to the harm-reduction siblings.

TripSit slugs are the anchor that lets a substance row join up with
``pyerowid`` / ``pypsychonaut`` (PsychonautWiki) substance pages and the
``metadatarr`` substance namespace. Each drug emits a flat ``extra`` dict whose
keys are namespaced ``tripsit_*``, mirroring the ``*_to_extra`` convention used
across the media-metadata clients.
"""
from __future__ import annotations

import re
from typing import List, Optional

from pytripsit.models import Drug

#: Cross-reference key prefixes for the harm-reduction sibling corpora. The
#: shared join value is the *normalised substance name* (lower-case, no spaces).
XREF_NAMESPACES = ("tripsit", "erowid", "psychonautwiki", "metadatarr")


def normalize_substance(name: str) -> str:
    """Normalise a substance name into a cross-corpus join key.

    Lower-cases, strips punctuation/whitespace to a single token so that
    ``"2C-B"``, ``"2c b"`` and ``"2cb"`` collapse to the same key. This is the
    value that maps a TripSit factsheet onto pyerowid / pypsychonaut / metadatarr
    substance names.
    """
    return re.sub(r"[^a-z0-9]+", "", (name or "").lower())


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
    """Convert a :class:`Drug` to a metadatarr-style ``extra`` dict.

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
