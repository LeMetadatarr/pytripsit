# IDs & cross-reference

TripSit slugs are the anchor that lets a substance row join up with the
harm-reduction sibling corpora — `pyerowid`, `pypsychonaut` (PsychonautWiki) —
and the `metadatarr` substance namespace. Each `Drug` can emit a flat `extra`
dict whose keys are namespaced `tripsit_*`, mirroring the `*_to_extra`
convention used across the media-metadata clients.

## `drug_to_extra(drug)`

Convert a `Drug` into a metadatarr-style `ExternalIds.extra` dict. The canonical
anchor is `tripsit_slug`.

```python
import pytripsit

d = pytripsit.get_drug("lsd")
extra = pytripsit.drug_to_extra(d)
# {
#   "tripsit_slug": "lsd",
#   "tripsit_url": "https://drugs.tripsit.me/lsd",
#   "tripsit_name": "LSD",
#   "tripsit_categories": "psychedelic",
#   "tripsit_aliases": "Acid, ...",
#   "tripsit_xref": "lsd, acid, ...",
#   "tripsit_roas": "Oral",
#   "tripsit_duration": "9-14 hours",
#   "tripsit_onset": "20-60 minutes",
#   "tripsit_after_effects": "...",
# }
```

Keys with empty values are omitted; `tripsit_slug` and `tripsit_url` are always
present.

## Joining to the sibling corpora

The shared join value is the **normalised substance name** (lower-case, no
punctuation/whitespace). `2C-B`, `2c b` and `2cb` all collapse to `2cb`.

```python
pytripsit.normalize_substance("2C-B")   # "2cb"

# All normalised join keys for a drug (slug + pretty name + aliases).
pytripsit.xref_keys(pytripsit.get_drug("2c-b"))
# ["2cb", "nexus", ...]
```

`XREF_NAMESPACES` documents the corpora that share this join value:
`("tripsit", "erowid", "psychonautwiki", "metadatarr")`.

To match a TripSit factsheet against a substance name from another corpus,
normalise both sides and compare:

```python
target = pytripsit.normalize_substance("MDMA")
hit = next(
    (d for d in pytripsit.get_all_drugs() if target in pytripsit.xref_keys(d)),
    None,
)
```

## URLs

```python
pytripsit.factsheet_url("lsd")   # "https://drugs.tripsit.me/lsd"

# Recover a slug from a tripsit.me factsheet/combo URL.
pytripsit.id_from_url("https://drugs.tripsit.me/factsheet/lsd")   # "lsd"
pytripsit.id_from_url("https://tripsit.me/combo?drug=mdma")       # "mdma"
pytripsit.id_from_url("https://example.com/nope")                 # None
```
