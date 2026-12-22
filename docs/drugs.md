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
None
['psychedelic', 'stimulant']
```

## Lookup

The first call reads all factsheets with `getAllDrugs` and keeps them in memory. `refresh=True` reads them again.

`get_drug(name)` matches the slug, the display name and each alias. The match ignores case and white space. It does not ignore punctuation, so `2xtest` does not find `2X-Test` ([issue 10](https://github.com/LeMetadatarr/pytripsit/issues/10)). It returns `None` for no match.

`None` never means that a substance or a dose is safe. It also does not mean that TripSit does not know the substance. A server error with HTTP status 200 is read as an empty list, and pytripsit keeps that list in memory. `get_drug` then returns `None` for every name until you call it with `refresh=True`.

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
| `dose` | Route of administration, then tier, then the amount as TripSit writes it |
| `dose_note` | Note on the amounts |
| `duration`, `onset`, `after_effects` | Text with the unit, such as `1-2 hours` |
| `properties` | The other text fields of the factsheet |
| `links`, `sources` | Links and citations from TripSit |

An empty value means that the response had no such field. It does not mean that there is no risk or no dose. `name`, `roas` (routes that have amounts), `all_names()` and `as_dict` are also there.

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
| `normalize_substance(name)` | Lower case, only `a` to `z` and digits |
| `xref_keys(drug)` | That form of each name of the drug |
| `factsheet_url(slug)` | `https://drugs.tripsit.me/<slug>` |
| `id_from_url(url)` | The slug from a `/factsheet/<slug>` or `?drug=<slug>` address, or `None` |

Two names can give the same key. Check a match before you join data about substances from two sources.

---
[Home](index.md) · [Next →](interactions.md)
