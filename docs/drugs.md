# Drugs

TripSit factsheets are fetched once from the `getAllDrugs` endpoint and cached
in-process. Each factsheet becomes a [`Drug`](models.md) dataclass.

## Fetching the corpus

```python
import pytripsit

drugs = pytripsit.get_all_drugs()        # List[Drug], cached
drugs = pytripsit.get_all_drugs(refresh=True)   # re-fetch from the API

by_slug = pytripsit.get_all_drugs_map()  # {slug: Drug}
mdma = by_slug["mdma"]
```

The first call hits the network; every later call returns the cached list until
you pass `refresh=True`.

## Looking up one drug

`get_drug` resolves a slug, the pretty name, or any alias. Matching is
case-insensitive and punctuation-insensitive, so `"2C-B"`, `"2c b"` and `"2cb"`
all resolve to the same factsheet. It returns `None` when nothing matches.

```python
acid = pytripsit.get_drug("acid")     # alias of LSD
assert acid is pytripsit.get_drug("lsd")
assert pytripsit.get_drug("not-a-real-drug") is None
```

## Inspecting a factsheet

```python
d = pytripsit.get_drug("ketamine")

d.slug            # "ketamine"
d.name            # pretty_name, falling back to slug
d.aliases         # ["Ket", "K", ...]
d.categories      # ["dissociative", ...]
d.summary         # short factsheet summary
d.roas            # routes of administration with a dose table
d.dose            # {RoA: {tier: dose_string}}, e.g. {"Insufflated": {"Light": "10-30mg", ...}}
d.dose_note       # free-text dosing caveat
d.duration        # "1-2 hours"
d.onset           # "5-15 minutes"
d.after_effects   # "1-12 hours"
d.duration_by_roa # {"Oral": "4-8 hours", ...}, empty without times per route
d.onset_by_roa    # as above, for the onset
d.after_effects_by_roa
d.properties      # free-text fields: avoid, half-life, marquis, ...
d.links           # related links
d.sources         # {label: [urls]}
```

`Drug` is iterable over its names via `all_names()` (slug + pretty name +
aliases, de-duplicated):

```python
for name in d.all_names():
    print(name)
```

## Categories

```python
cats = pytripsit.categories()   # sorted distinct categories across the corpus
# ['benzodiazepine', 'depressant', 'dissociative', 'opioid', 'psychedelic', ...]
```

Filter the corpus by category with a comprehension:

```python
psychedelics = [d for d in pytripsit.get_all_drugs() if "psychedelic" in d.categories]
```

## Serialising

Every `Drug` has an `as_dict` property for plain-JSON output:

```python
import json
print(json.dumps(pytripsit.get_drug("lsd").as_dict, indent=2, ensure_ascii=False))
```

---
[← Quickstart](quickstart.md) · [Home](README.md) · [Interactions & combos →](interactions.md)
