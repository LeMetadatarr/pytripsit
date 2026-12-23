# Models
<!-- agent-hint
covers: the fields of Drug and Interaction
source: pytripsit/models.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: index.md
-->

Two typed dataclasses, both importable from the package root. Each has an
`as_dict` property for JSON output and a `from_api(...)` classmethod that builds
it from a raw TripSit response object (cleaning unicode and whitespace along the
way).

## `Drug`

One TripSit factsheet, built from a value of the `getAllDrugs` slug→factsheet
mapping.

| Field | Type | Notes |
| --- | --- | --- |
| `slug` | `str` | TripSit factsheet slug (the cross-link anchor). |
| `pretty_name` | `str` | Display name. |
| `aliases` | `List[str]` | Alternate names. |
| `categories` | `List[str]` | e.g. `psychedelic`, `dissociative`. |
| `summary` | `str` | Short factsheet summary. |
| `dose` | `Dict[str, Dict[str, str]]` | `{RoA: {tier: dose_string}}`. Tiers are `Light`/`Common`/`Strong`/`Heavy`/... A route with no tiers has `{"raw": text}`. |
| `dose_note` | `str` | Free-text dosing caveat. |
| `duration` | `str` | e.g. `"9-14 hours"`. With times per route: `"Oral: 4-8 hours; Rectal: 3-5 hours"`. |
| `onset` | `str` | e.g. `"20-60 minutes"`, or per route. |
| `after_effects` | `str` | e.g. `"1-12 hours"`, or per route. |
| `duration_by_roa` | `Dict[str, str]` | `{RoA: time}`. Empty when TripSit names no route, gives no time, or sends a shape that the library does not know. Then read `duration`, and do not assume a route. |
| `onset_by_roa` | `Dict[str, str]` | As above, for the onset. |
| `after_effects_by_roa` | `Dict[str, str]` | As above, for the after-effects. |
| `properties` | `Dict[str, str]` | Free-text factsheet fields (avoid, half-life, marquis, ...). |
| `links` | `Dict[str, str]` | Related links. |
| `sources` | `Dict[str, List[str]]` | `{label: [urls]}`. |

Helpers:

- `name` (property): `pretty_name`, falling back to `slug`.
- `roas` (property): routes of administration that have a dose table.
- `all_names()`: slug + pretty name + aliases, de-duplicated case-insensitively.
- `as_dict` (property): full plain-dict view.
- `Drug.from_api(slug, data)`: build from a raw factsheet dict.
- `str(drug)` → `pretty_name or slug`.

```py
d = pytripsit.get_drug("lsd")
d.name              # "LSD"
d.roas              # ["Oral", ...]
d.all_names()       # ["lsd", "LSD", "Acid", ...]
```

## `Interaction`

A TripSit drug-pair interaction result, returned by `getInteraction/<a>/<b>`.

| Field | Type | Notes |
| --- | --- | --- |
| `drug_a` / `drug_b` | `str` | The inputs passed to `get_interaction`. |
| `status` | `str` | A label of `pytripsit.models.RATINGS`, `"unknown rating"`, or `""` when the answer holds no rating. |
| `category_a` / `category_b` | `str` | Echoed drug keys from TripSit. `category_matrix` relabels them with category names. |
| `definition` | `str` | What the status means. |
| `note` | `str` | Pair-specific note. |
| `color` | `str` | Presentation colour. |
| `emoji` | `str` | Presentation emoji. |
| `thumbnail` | `str` | Chart thumbnail URL. |
| `source` | `str` | Source attribution. |
| `found` | `bool` | `True` only for a known label. `False` does not mean that the pair is safe. |
| `unknown_rating` | `str` | The raw rating text that the library does not classify, else `""`. |
| `conflict` | `List[str]` | All rating texts when the answer holds different ones. `status` is then the most severe known label, or `"unknown rating"`. |

Helpers:

- `as_dict` (property): full plain-dict view.
- `Interaction.from_api(drug_a, drug_b, data)`: build from a `getInteraction`
  data object. An error item or an object without a known rating yields
  `found=False`.
- `rating` (property): the text for display, which is the label,
  `unknown rating '<text>'` or `no rating`, with the conflicting ratings.
- `str(inter)` → `"<a> + <b>: <rating>"`.

```py
i = pytripsit.get_interaction("lsd", "mdma")
i.as_dict["status"]   # "Low Risk & Synergy"
str(i)                # "lsd + mdma: Low Risk & Synergy"
```


---
[← Prev](interactions.md) · [Home](index.md) · [Next →](dataset.md)
