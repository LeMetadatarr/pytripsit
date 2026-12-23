---
name: pytripsit
description: Look up TripSit drug factsheets and interactions for accessible voice-first harm-reduction info on behalf of users who cannot navigate the website.
---
# pytripsit — TripSit for agents

## When to use

Use this skill when a user asks a harm-reduction question about a substance or
drug combination — especially when they cannot navigate a website themselves
(blind users, voice-only interfaces, screen-reader users). TripSit publishes
factual, non-judgmental harm-reduction data: dosage ranges, onset and duration,
and interaction risk between substance pairs. All answers should be read aloud
clearly and stated in plain language.

## Install

`pytripsit` is not on PyPI. Install from a clone, with Python 3.11 or later.

```bash
git clone https://github.com/LeMetadatarr/pytripsit
cd pytripsit
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow .
```

## Core operations

### `get_all_drugs(refresh=False) -> List[Drug]`

Returns every TripSit factsheet as a list of `Drug` objects (cached in-process).

```python
from pytripsit import get_all_drugs
drugs = get_all_drugs()
print(len(drugs), "substances in the TripSit database")
```

Key `Drug` fields: `slug`, `pretty_name`, `aliases`, `categories`, `summary`,
`dose` (`{RoA: {tier: dose_string}}`, or `{RoA: {"raw": text}}` for a route
without tiers), `duration`, `onset`, `after_effects`,
`duration_by_roa`, `onset_by_roa`, `after_effects_by_roa`,
`dose_note`, `properties`, `links`.

---

### `get_all_drugs_map(refresh=False) -> Dict[str, Drug]`

Like `get_all_drugs` but returns `{slug: Drug}` for direct key access.

```python
from pytripsit import get_all_drugs_map
drugs = get_all_drugs_map()
mdma = drugs["mdma"]
print(mdma.summary)
```

---

### `get_drug(name_or_alias, refresh=False) -> Optional[Drug]`

Look up one substance by slug, pretty name, or alias (case/punctuation-insensitive).
Returns `None` if no factsheet matches. `None` never means that a substance or a
dose is safe. A name that fits more than one drug raises `AmbiguousDrugName`;
its `candidates` holds the slugs. A `+`, `-` or `±` before a name is part of
the name. A name that opens with another group of signs matches only itself.

```python
from pytripsit import get_drug
drug = get_drug("MDMA")
if drug:
    print(drug.pretty_name)          # "MDMA"
    print(drug.duration)             # e.g. "3-5 hours"
    print(drug.onset)                # e.g. "20-70 minutes"
    print(drug.duration_by_roa)      # {route: time}, or {} without times per route
    print(drug.onset_by_roa)         # the same; also after_effects_by_roa
    for roa, tiers in drug.dose.items():
        print(roa, tiers)            # {'Common': '75-125mg', ...}
```

---

### `get_interaction(drug_a, drug_b) -> Interaction`

Fetch the TripSit interaction between two substances (by slug, name, or alias).
Live request each call. `found` is `True` only for a rating that the library
knows. `found=False` has two causes: TripSit has no entry for the pair, or it
sent a rating that the library does not know. No entry can also mean that
TripSit does not know one of the names. A broken answer raises `TripSitError`.

```python
from pytripsit import get_interaction
ix = get_interaction("mdma", "alcohol")
print(ix.status)          # a known label, "unknown rating", or "" for no entry
print(ix.unknown_rating)  # the raw text of a rating that is not classified
print(ix.conflict)        # all labels, when TripSit sent different ones
print(ix.definition)      # human-readable explanation
print(ix.note)            # optional extra note
```

Key `Interaction` fields: `drug_a`, `drug_b`, `status`, `unknown_rating`,
`conflict`, `definition`, `note`, `found`.

---

### `categories(refresh=False) -> List[str]`

Sorted list of distinct drug categories present across all factsheets.

```python
from pytripsit import categories
print(categories())
# ['benzodiazepine', 'depressant', 'dissociative', 'empathogen', ...]
```

---

### `category_matrix(exemplars=None, *, include_self=True) -> List[Interaction]`

Derives the TripSit category-by-category combo chart. Issues one live request
per unordered category pair using one exemplar drug per category. Returns a list
of `Interaction` objects with `category_a`/`category_b` set to the category
names.

```python
from pytripsit import category_matrix
matrix = category_matrix()
for ix in matrix:
    print(f"{ix.category_a} + {ix.category_b}: {ix.rating}")
```

Note: issues O(n²/2) requests — the default 2-second delay between calls is
intentional (TripSit rate-limits). Do not call this on every user query; cache
the result.

---

## Access notes

Open TripSit JSON API — no API key required. The base URL is the public
TripSit API endpoint. Transport is handled automatically by `pytripsit.transport`.
Use `pytripsit.set_delay(seconds)` to tune the per-request delay if needed.

## Speaking the results (accessibility)

- Read dose ranges as plain prose: "A common oral dose of MDMA is 75 to 125
  milligrams. TripSit gives an onset of 20 to 70 minutes and a duration of 3 to
  5 hours, and does not say for which route."
- Say each amount with its route, and each time with its route when TripSit
  names one. Never give the amount or the time of one route for another route.
  If the route that the user asks about is not there, say that TripSit gives no
  value for it.
- Say the unit as TripSit writes it: `ug` is micrograms, `mg` is milligrams. If
  a value has no unit, say so and do not add one. An empty field does not mean
  that there is no dose or no risk.
- State interaction severity directly: "MDMA and alcohol: Caution. [definition
  text]." For the labels `Dangerous` and `Serotonin Syndrome`, which have the same severity, say the label first.
- Answer "is it safe to combine X and Y?" from `get_interaction`. Never answer
  that a pair is safe. There are three cases:
  - Known rating (`found` is `True`): say the `status` label as it is, then the
    `definition`. A "Low Risk" label is not a statement that the pair is safe.
  - Rating that the library does not know (`unknown_rating` is not empty): say
    "TripSit rates this pair as '<unknown_rating>'. This library does not
    classify that rating, so do not take it as safe."
  - No entry (`status` is empty): say "TripSit gives no rating for this pair,
    or it does not know one of the names. This does not mean that the pair is
    safe."
- If `conflict` is not empty, say that TripSit sent different ratings and name
  each of them.
- If the call raises an error, say that the rating could not be read. Do not
  say that there is no entry.
- Keep responses factual and non-judgmental. Never moralize or add unsolicited
  warnings beyond what TripSit's own data states.
