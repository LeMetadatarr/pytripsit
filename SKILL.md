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

```bash
pip install pytripsit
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
`dose` (`{RoA: {tier: dose_string}}`), `duration`, `onset`, `after_effects`,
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
Returns `None` if no factsheet matches.

```python
from pytripsit import get_drug
drug = get_drug("MDMA")
if drug:
    print(drug.pretty_name)          # "MDMA"
    print(drug.duration)             # e.g. "3 - 5 hours"
    print(drug.onset)                # e.g. "30 - 60 minutes"
    for roa, tiers in drug.dose.items():
        print(roa, tiers)            # {"Common": "75 - 125 mg", ...}
```

---

### `get_interaction(drug_a, drug_b) -> Interaction`

Fetch the TripSit interaction between two substances (by slug, name, or alias).
Live request each call. Returns an `Interaction` with `found=False` when TripSit
has no data for the pair.

```python
from pytripsit import get_interaction
ix = get_interaction("mdma", "alcohol")
print(ix.status)      # e.g. "Caution" / "Dangerous" / "Low Risk & Synergy"
print(ix.definition)  # human-readable explanation
print(ix.note)        # optional extra note
print(ix.found)       # False if TripSit has no entry for this pair
```

Key `Interaction` fields: `drug_a`, `drug_b`, `status`, `definition`, `note`,
`found`.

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
    print(f"{ix.category_a} + {ix.category_b}: {ix.status}")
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
  milligrams. Onset is 30 to 60 minutes, and effects last 3 to 5 hours."
- State interaction severity directly: "MDMA and alcohol: Caution. [definition
  text]." For `Dangerous` status, lead with "Warning — dangerous combination."
- Answer "is it safe to combine X and Y?" with the `status` and `definition`
  from `get_interaction`. If `found=False`, say "TripSit has no interaction
  data for this pair."
- Keep responses factual and non-judgmental. Never moralize or add unsolicited
  warnings beyond what TripSit's own data states.
