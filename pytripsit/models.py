"""Typed data models for TripSit JSON API objects."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


#: The rating labels that are known. No other text counts as a rating.
RATINGS = (
    "Low Risk & Synergy",
    "Low Risk & No Synergy",
    "Low Risk & Decrease",
    "Caution",
    "Unsafe",
    "Dangerous",
)


class TripSitError(RuntimeError):
    """TripSit answered, but the answer holds no usable data."""


@dataclass
class Drug:
    """A TripSit drug factsheet.

    Built from one value of the ``getAllDrugs`` slug→factsheet mapping. Doses
    are keyed by route of administration (RoA), each RoA mapping a tier
    (``Light``/``Common``/``Strong``/``Heavy``/...) to a dose string.
    """

    slug: str
    pretty_name: str = ""
    aliases: List[str] = field(default_factory=list)
    categories: List[str] = field(default_factory=list)
    summary: str = ""
    # {RoA: {tier: dose_string}}
    dose: Dict[str, Dict[str, str]] = field(default_factory=dict)
    dose_note: str = ""
    duration: str = ""
    onset: str = ""
    after_effects: str = ""
    # Free-text factsheet fields (avoid, half-life, marquis, etc.).
    properties: Dict[str, str] = field(default_factory=dict)
    links: Dict[str, str] = field(default_factory=dict)
    sources: Dict[str, List[str]] = field(default_factory=dict)

    def __str__(self) -> str:
        return self.pretty_name or self.slug

    @property
    def name(self) -> str:
        """Alias for :attr:`pretty_name` (falls back to slug)."""
        return self.pretty_name or self.slug

    @property
    def roas(self) -> List[str]:
        """Routes of administration with a dose table."""
        return list(self.dose.keys())

    def all_names(self) -> List[str]:
        """Slug + pretty_name + aliases, de-duplicated (case-insensitive)."""
        from pytripsit._clean import dedupe

        return dedupe([self.slug, self.pretty_name, *self.aliases])

    @property
    def as_dict(self) -> dict:
        return {
            "slug": self.slug,
            "pretty_name": self.pretty_name,
            "aliases": self.aliases,
            "categories": self.categories,
            "summary": self.summary,
            "dose": self.dose,
            "dose_note": self.dose_note,
            "duration": self.duration,
            "onset": self.onset,
            "after_effects": self.after_effects,
            "properties": self.properties,
            "links": self.links,
            "sources": self.sources,
        }

    @classmethod
    def from_api(cls, slug: str, data: dict) -> "Drug":
        """Build a :class:`Drug` from a raw TripSit factsheet dict."""
        from pytripsit._clean import clean_str, dedupe, format_unit

        data = data or {}
        props_raw = data.get("properties") or {}
        properties = {
            clean_str(k): clean_str(v)
            for k, v in props_raw.items()
            if isinstance(v, str) and clean_str(v)
        }

        summary = clean_str(props_raw.get("summary")) if isinstance(
            props_raw.get("summary"), str
        ) else ""

        dose_raw = data.get("formatted_dose") or {}
        dose: Dict[str, Dict[str, str]] = {}
        if isinstance(dose_raw, dict):
            for roa, tiers in dose_raw.items():
                if isinstance(tiers, dict):
                    dose[clean_str(roa)] = {
                        clean_str(t): clean_str(v) for t, v in tiers.items()
                    }

        links = {}
        if isinstance(data.get("links"), dict):
            links = {clean_str(k): clean_str(v) for k, v in data["links"].items()}

        sources = {}
        if isinstance(data.get("sources"), dict):
            for key, vals in data["sources"].items():
                if isinstance(vals, list):
                    sources[clean_str(key)] = [clean_str(v) for v in vals if v]

        return cls(
            slug=clean_str(slug) or clean_str(data.get("name")),
            pretty_name=clean_str(data.get("pretty_name")),
            aliases=dedupe(data.get("aliases")),
            categories=dedupe(data.get("categories")),
            summary=summary,
            dose=dose,
            dose_note=clean_str(data.get("dose_note") or props_raw.get("dose_note")),
            duration=format_unit(data.get("formatted_duration")),
            onset=format_unit(data.get("formatted_onset")),
            after_effects=format_unit(data.get("formatted_aftereffects")),
            properties=properties,
            links=links,
            sources=sources,
        )


@dataclass
class Interaction:
    """A TripSit drug-pair interaction result.

    Returned by ``getInteraction/<a>/<b>``. TripSit echoes the resolved drug
    keys back as ``interactionCategoryA``/``B`` (they are the drugs, not broad
    categories — see :func:`pytripsit.api.category_matrix` for the category
    chart). ``status`` is TripSit's risk label (``Low Risk & Synergy``,
    ``Caution``, ``Unsafe``, ``Dangerous``, ...), one of :data:`RATINGS`.

    ``found`` is ``True`` only with such a label. Any other text is moved to
    ``unknown_rating``. ``found=False`` means that no rating is known, not that
    the pair is safe.
    """

    drug_a: str
    drug_b: str
    status: str = ""
    category_a: str = ""
    category_b: str = ""
    definition: str = ""
    note: str = ""
    color: str = ""
    emoji: str = ""
    thumbnail: str = ""
    source: str = ""
    found: bool = True
    unknown_rating: str = ""

    def __post_init__(self) -> None:
        if self.status.casefold() not in (r.casefold() for r in RATINGS):
            self.unknown_rating = self.status or self.unknown_rating
            self.status = ""
        self.found = self.found and bool(self.status)

    @property
    def rating(self) -> str:
        """The rating for display: the label, or why there is none."""
        if self.found:
            return self.status
        if self.unknown_rating:
            return f"unknown rating {self.unknown_rating!r}"
        return "no rating"

    def __str__(self) -> str:
        return f"{self.drug_a} + {self.drug_b}: {self.rating}"

    @property
    def as_dict(self) -> dict:
        return {
            "drug_a": self.drug_a,
            "drug_b": self.drug_b,
            "status": self.status,
            "category_a": self.category_a,
            "category_b": self.category_b,
            "definition": self.definition,
            "note": self.note,
            "color": self.color,
            "emoji": self.emoji,
            "thumbnail": self.thumbnail,
            "source": self.source,
            "found": self.found,
            "unknown_rating": self.unknown_rating,
        }

    @classmethod
    def from_api(cls, drug_a: str, drug_b: str, data: dict) -> "Interaction":
        """Build an :class:`Interaction` from a ``getInteraction`` data object.

        Pass the inner ``data[0]`` object. An error object yields
        ``found=False`` with empty fields. An object without a known rating
        yields ``found=False`` with ``status=""`` and keeps its other fields.
        """
        from pytripsit._clean import clean_str

        data = data or {}
        if data.get("err"):
            return cls(drug_a=clean_str(drug_a), drug_b=clean_str(drug_b),
                       status="", found=False)
        texts = [
            clean_str(str(data[key]))
            for key in ("status", "result")
            if data.get(key) is not None
        ]
        known = [t for t in texts if t.casefold() in (r.casefold() for r in RATINGS)]
        return cls(
            drug_a=clean_str(drug_a),
            drug_b=clean_str(drug_b),
            status=next((t for t in known + texts if t), ""),
            category_a=clean_str(data.get("interactionCategoryA")),
            category_b=clean_str(data.get("interactionCategoryB")),
            definition=clean_str(data.get("definition")),
            note=clean_str(data.get("note")),
            color=clean_str(data.get("color")),
            emoji=clean_str(data.get("emoji")),
            thumbnail=clean_str(data.get("thumbnail")),
            source=clean_str(data.get("source")),
        )
