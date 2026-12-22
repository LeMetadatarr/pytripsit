"""High-level TripSit API: drug factsheets, interactions, category matrix.

All network access flows through :mod:`pytripsit.transport`. The full drug list
is fetched once and cached in-process; pass ``refresh=True`` to re-fetch.
"""
from __future__ import annotations

from typing import Callable, Dict, List, Optional, Tuple

from pytripsit import ids, transport
from pytripsit._clean import slugify
from pytripsit.models import Drug, Interaction, TripSitError

# One representative drug slug per TripSit category, used to derive the
# category-by-category combo matrix (TripSit's interaction endpoint takes drug
# slugs, not category names). Chosen as common, well-documented exemplars.
CATEGORY_EXEMPLARS: Dict[str, str] = {
    "psychedelic": "lsd",
    "stimulant": "mdma",
    "depressant": "alcohol",
    "dissociative": "ketamine",
    "opioid": "heroin",
    "benzodiazepine": "alprazolam",
    "barbiturate": "phenobarbital",
    "empathogen": "mdma",
    "deliriant": "dph",
    "research-chemical": "2c-b",
    "ssri": "fluoxetine",
    "nootropic": "piracetam",
    "supplement": "melatonin",
    "habit-forming": "nicotine",
}

_drug_cache: Optional[Dict[str, Drug]] = None
_alias_index: Optional[Dict[str, Tuple[str, ...]]] = None


class AmbiguousDrugName(LookupError):
    """A name fits more than one drug. ``candidates`` holds their slugs."""

    def __init__(self, name: str, candidates: Tuple[str, ...]) -> None:
        super().__init__(f"{name!r} fits more than one drug: {', '.join(candidates)}")
        self.candidates = candidates


def _build_alias_index(
    drugs: Dict[str, Drug], key: Callable[[str], str] = slugify
) -> Dict[str, Tuple[str, ...]]:
    """Map each name key to the slugs of the drugs that claim it.

    A slug wins over a display name, and a display name wins over an alias.
    """
    index: Dict[str, Tuple[str, ...]] = {}
    for names in (lambda d: [d.slug], lambda d: [d.pretty_name],
                  lambda d: d.aliases):
        claims: Dict[str, set] = {}
        for slug, drug in drugs.items():
            for name in names(drug):
                claims.setdefault(key(name), set()).add(slug)
        for k, slugs in claims.items():
            if k and k not in index:
                index[k] = tuple(sorted(slugs))
    return index


def _is_factsheet(entry: object) -> bool:
    if not isinstance(entry, dict):
        return False
    return any(isinstance(entry.get(k), str) and entry[k].strip()
               for k in ("name", "pretty_name"))


def get_all_drugs(refresh: bool = False) -> List[Drug]:
    """Fetch every TripSit factsheet as a list of :class:`Drug` objects.

    Result is cached in-process. Pass ``refresh=True`` to re-fetch from the API.

    Raises:
        TripSitError: the response has an error, no factsheets or a malformed
            one. Nothing is cached, so an unloaded list never reads as "no such drug".
    """
    global _drug_cache, _alias_index
    if _drug_cache is None or refresh:
        payload = transport.get_json("getAllDrugs")
        data = payload.get("data")
        mapping = data[0] if isinstance(data, list) and data else None
        if (payload.get("err") or not isinstance(mapping, dict) or not mapping
                or not all(_is_factsheet(fs) for fs in mapping.values())):
            raise TripSitError("getAllDrugs returned no usable factsheets")
        drugs = {slug: Drug.from_api(slug, fs) for slug, fs in mapping.items()}
        _drug_cache, _alias_index = drugs, _build_alias_index(drugs)
    return list(_drug_cache.values())


def get_all_drugs_map(refresh: bool = False) -> Dict[str, Drug]:
    """Like :func:`get_all_drugs` but returns the ``{slug: Drug}`` mapping."""
    get_all_drugs(refresh=refresh)
    assert _drug_cache is not None
    return dict(_drug_cache)


def get_drug(name_or_alias: str, refresh: bool = False) -> Optional[Drug]:
    """Look up one drug by slug, pretty name, or alias (case/punct-insensitive).

    Punctuation is ignored, but not a ``+``, a minus sign, a prime or the
    break between two numbers. Returns ``None`` if no factsheet matches.

    Raises:
        AmbiguousDrugName: the name fits more than one drug.
    """
    get_all_drugs(refresh=refresh)
    assert _drug_cache is not None and _alias_index is not None
    key = slugify(name_or_alias)
    slugs = _alias_index.get(key)
    if slugs is None:
        loose = _build_alias_index(_drug_cache, ids.normalize_substance)
        slugs = loose.get(ids.normalize_substance(name_or_alias))
    if slugs is None:
        return None
    if len(slugs) > 1:
        raise AmbiguousDrugName(name_or_alias, slugs)
    return _drug_cache[slugs[0]]


def get_interaction(drug_a: str, drug_b: str) -> Interaction:
    """Fetch the TripSit interaction between two drugs (by slug/name/alias).

    The pair is queried live each call (no caching). An error item, or a
    response without a known rating, yields ``found=False``.

    Raises:
        TripSitError: the response reports an error or has another shape.
    """
    payload = transport.get_interaction_json(drug_a, drug_b)
    data = payload.get("data")
    if payload.get("err") or not isinstance(data, list):
        raise TripSitError("getInteraction returned an error or no data list")
    obj = data[0] if data else {}
    if not isinstance(obj, dict) or "error" in obj:
        raise TripSitError("getInteraction returned an error item")
    return Interaction.from_api(drug_a, drug_b, obj)


def categories(refresh: bool = False) -> List[str]:
    """Distinct drug categories present in the factsheet corpus (sorted)."""
    cats: set = set()
    for drug in get_all_drugs(refresh=refresh):
        cats.update(drug.categories)
    return sorted(cats)


def category_matrix(
    exemplars: Optional[Dict[str, str]] = None,
    *,
    include_self: bool = True,
) -> List[Interaction]:
    """Derive the category-by-category combo matrix.

    TripSit's famous combo chart is category × category, but the public API only
    resolves *drug* pairs. This calls :func:`get_interaction` once per unordered
    category pair using one exemplar drug per category, and tags each result
    with its category labels.

    Args:
        exemplars: ``{category: drug_slug}`` overrides; defaults to
            :data:`CATEGORY_EXEMPLARS`.
        include_self: also query each category against itself.

    Returns:
        One :class:`Interaction` per category pair. ``category_a``/``category_b``
        hold the *category* names; ``drug_a``/``drug_b`` hold the exemplars used.

    Note:
        This issues O(n²/2) live requests and TripSit rate-limits hard — keep
        ``transport.set_delay`` generous (the default is 2 s).
    """
    table = dict(exemplars or CATEGORY_EXEMPLARS)
    cats = sorted(table)
    out: List[Interaction] = []
    for i, cat_a in enumerate(cats):
        for cat_b in cats[i if include_self else i + 1:]:
            inter = get_interaction(table[cat_a], table[cat_b])
            # Relabel with the categories these exemplars stand for.
            inter.category_a = cat_a
            inter.category_b = cat_b
            out.append(inter)
    return out
