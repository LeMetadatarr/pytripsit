# Factsheets
<!-- agent-hint
covers: how to look up a TripSit factsheet and what its fields are
source: pytripsit/api.py, pytripsit/models.py, pytripsit/ids.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: interactions.md
-->

This page looks up one factsheet and builds identifiers from it. The data comes from TripSit. The examples use [synthetic responses](fixtures/README.md).

## Example

```python
import pytripsit

drug = pytripsit.get_drug("EX-1")
print(drug.slug, drug.aliases)
print(drug.dose, drug.onset)
print(pytripsit.get_drug("2xtest"))
print(pytripsit.categories())
```

```text
exampline ['ex-1', 'sample dust']
{'Oral': {'Light': '1 unit'}} 10-20 minutes
2X-Test
['psychedelic', 'stimulant']
```

## Lookup

The first call reads all factsheets with `getAllDrugs` and keeps them in memory. `refresh=True` reads them again.

`get_drug(name)` matches the slug, the display name and each alias. The match ignores case, white space and punctuation without meaning, so `2xtest` finds `2X-Test`. A `+`, `-` or `±` before a name is part of the name. A name that opens with another group of signs matches only itself, so `~exampline` gives no match.

It returns `None` when no factsheet matches. `None` never means that a substance or a dose is safe. It raises `AmbiguousDrugName`, a `LookupError`, when the name fits more than one drug. `candidates` holds their slugs.

A response with an error, with no factsheets or with a malformed factsheet raises `TripSitError`, and nothing is kept in memory. A response that holds only a part of the factsheets, each well formed, is accepted: the library cannot detect it, and `get_drug` returns `None` for the others.

| Call | Returns |
| :--- | :--- |
| `get_drug(name_or_alias, refresh=False)` | `Drug` or `None` |
| `get_all_drugs(refresh=False)` | List of `Drug` |
| `get_all_drugs_map(refresh=False)` | Dictionary of slug to `Drug` |
| `categories(refresh=False)` | Sorted list of the categories |

## Fields of `Drug`

| Field | Content |
| :--- | :--- |
| `slug`, `pretty_name`, `aliases`, `categories` | Names and categories |
| `summary` | `properties.summary` of TripSit |
| `dose` | Route of administration, then tier, then the amount as TripSit writes it. A route with no tiers has its amount under `raw`. A whole chart of another shape is in `properties["formatted_dose"]` |
| `dose_note` | Note on the amounts |
| `duration`, `onset`, `after_effects` | Text, such as `1-2 hours`. With times for each route, `Oral: 4-8 hours; Rectal: 3-5 hours` |
| `duration_by_roa`, `onset_by_roa`, `after_effects_by_roa` | Route, then time. Empty when the factsheet names no route, gives no time, or has a shape that the library does not know. The text field then holds what TripSit sent, and no route may be assumed |
| `properties` | The other text fields of the factsheet |
| `links`, `sources` | Links and citations from TripSit |

A time or an amount of a shape that the library does not know is kept as raw text, such as JSON. A unit without a number gives an empty value. A number without a unit stays without one: do not assume hours or minutes. A time with a word that is not known has no unit. An empty value means that the library read no value from the response. It does not mean that there is no risk or no dose. `name`, `roas` (the routes in `dose`), `all_names()` and `as_dict` are also there.

`Drug` does not hold the `combos`, effect lists or effect links that a factsheet response can have.

## Identifiers

```python
import pytripsit

drug = pytripsit.get_drug("exampline")
print(pytripsit.drug_to_extra(drug)["tripsit_xref"])
print(pytripsit.normalize_substance("2X-Test"))
print(pytripsit.id_from_url("https://tripsit.me/combo?drug=exampline"))
```

```text
exampline, ex1, sampledust
2xtest
exampline
```

| Call | Result |
| :--- | :--- |
| `drug_to_extra(drug)` | Dictionary of strings with `tripsit_` keys |
| `normalize_substance(name)` | Join key: lower case, without white space and punctuation without meaning. Letters, digits, `+`, `±`, primes, a minus sign and the break between two numbers stay. A Greek letter is written as its name |
| `xref_keys(drug)` | That form of each name of the drug |
| `factsheet_url(slug)` | `https://drugs.tripsit.me/<slug>` |
| `id_from_url(url)` | The slug from a `/factsheet/<slug>` or `?drug=<slug>` address, or `None` |

Two names can give the same key. Check a match before you join data about substances from two sources.

---
[Home](index.md) · [Next →](interactions.md)
