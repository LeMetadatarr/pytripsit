"""Typed data models for TripSit JSON API objects."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


#: The known rating labels and their severity. No other text is a rating.
RATINGS = {
    "Low Risk & Synergy": 1,
    "Low Risk & No Synergy": 1,
    "Low Risk & Decrease": 1,
    "Caution": 2,
    "Unsafe": 3,
    "Dangerous": 4,
    "Serotonin Syndrome": 4,
}
_SEVERITY = {label.casefold(): level for label, level in RATINGS.items()}
_WORST = max(RATINGS.values())

#: ``status`` when TripSit sends a rating text that is not in :data:`RATINGS`.
UNKNOWN = "unknown rating"


class TripSitError(RuntimeError):
    """TripSit answered, but the answer holds no usable data."""


def _list(value: object) -> list:
    return value if isinstance(value, list) else []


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
    # Text such as "1-2 hours"; with routes, "Oral: 4-8 hours; Rectal: 3-5 hours".
    duration: str = ""
    onset: str = ""
    after_effects: str = ""
    # {RoA: time}, empty when the factsheet gives one time for all routes
    duration_by_roa: Dict[str, str] = field(default_factory=dict)
    onset_by_roa: Dict[str, str] = field(default_factory=dict)
    after_effects_by_roa: Dict[str, str] = field(default_factory=dict)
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
            "duration_by_roa": self.duration_by_roa,
            "onset_by_roa": self.onset_by_roa,
            "after_effects_by_roa": self.after_effects_by_roa,
            "properties": self.properties,
            "links": self.links,
            "sources": self.sources,
        }

    @classmethod
    def from_api(cls, slug: str, data: dict) -> "Drug":
        """Build a :class:`Drug` from a raw TripSit factsheet dict."""
        from pytripsit._clean import clean_str, dedupe, format_times, raw_text

        data = data or {}
        props_raw = data.get("properties")
        if not isinstance(props_raw, dict):
            props_raw = {}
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
                        clean_str(t): raw_text(v) for t, v in tiers.items()
                    }
                elif raw_text(tiers):
                    dose[clean_str(roa)] = {"raw": raw_text(tiers)}
        elif raw_text(dose_raw):
            properties["formatted_dose"] = raw_text(dose_raw)

        links = {}
        if isinstance(data.get("links"), dict):
            links = {clean_str(k): clean_str(v) for k, v in data["links"].items()}

        sources = {}
        if isinstance(data.get("sources"), dict):
            for key, vals in data["sources"].items():
                if isinstance(vals, list):
                    sources[clean_str(key)] = [clean_str(v) for v in vals if v]

        duration, duration_by_roa = format_times(data.get("formatted_duration"))
        onset, onset_by_roa = format_times(data.get("formatted_onset"))
        after, after_by_roa = format_times(data.get("formatted_aftereffects"))

        return cls(
            slug=clean_str(slug) or clean_str(data.get("name")),
            pretty_name=clean_str(data.get("pretty_name")),
            aliases=dedupe(_list(data.get("aliases"))),
            categories=dedupe(_list(data.get("categories"))),
            summary=summary,
            dose=dose,
            dose_note=clean_str(data.get("dose_note") or props_raw.get("dose_note")),
            duration=duration,
            onset=onset,
            after_effects=after,
            duration_by_roa=duration_by_roa,
            onset_by_roa=onset_by_roa,
            after_effects_by_roa=after_by_roa,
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

    ``found`` is ``True`` only with such a label. For any other text, ``status``
    is ``"unknown rating"`` and ``unknown_rating`` holds the text. If the answer
    holds different ratings, ``conflict`` lists them all and ``status`` is the
    most severe; an unknown text wins over all but the most severe labels.
    ``found=False`` means that no rating is known, not that the pair is safe.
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
    conflict: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.status and self.status != UNKNOWN \
                and self.status.casefold() not in _SEVERITY:
            self.unknown_rating, self.status = self.status, UNKNOWN
        self.found = self.found and self.status.casefold() in _SEVERITY

    @property
    def rating(self) -> str:
        """The rating for display: the label, or why there is none."""
        if self.found:
            text = self.status
        elif self.unknown_rating:
            text = f"{UNKNOWN} {self.unknown_rating!r}"
        else:
            text = "no rating"
        if self.conflict:
            text += f" (conflicting ratings: {', '.join(self.conflict)})"
        return text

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
            "conflict": self.conflict,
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
        texts: Dict[str, str] = {}
        for key in ("status", "result"):
            text = clean_str(str(data[key])) if data.get(key) is not None else ""
            if text:
                texts.setdefault(text.casefold(), text)
        worst = max((k for k in texts if k in _SEVERITY),
                    key=_SEVERITY.__getitem__, default=None)
        unknown = [t for k, t in texts.items() if k not in _SEVERITY]
        if worst and (not unknown or _SEVERITY[worst] == _WORST):
            status = texts[worst]
        else:
            status = UNKNOWN if unknown else ""
        return cls(
            drug_a=clean_str(drug_a),
            drug_b=clean_str(drug_b),
            status=status,
            unknown_rating=" / ".join(unknown),
            conflict=list(texts.values()) if len(texts) > 1 else [],
            category_a=clean_str(data.get("interactionCategoryA")),
            category_b=clean_str(data.get("interactionCategoryB")),
            definition=clean_str(data.get("definition")),
            note=clean_str(data.get("note")),
            color=clean_str(data.get("color")),
            emoji=clean_str(data.get("emoji")),
            thumbnail=clean_str(data.get("thumbnail")),
            source=clean_str(data.get("source")),
        )
