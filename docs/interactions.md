# Interactions & combos

TripSit's interaction endpoint resolves *drug pairs* (by slug/name/alias) and
returns a risk label. The famous TripSit combo chart, however, is
*category × category*. `pytripsit` exposes both: per-pair lookups and a derived
category matrix built from one exemplar drug per category.

## A single drug pair

```python
import pytripsit

inter = pytripsit.get_interaction("lsd", "mdma")
print(inter)              # "lsd + mdma: Low Risk & Synergy"

inter.drug_a, inter.drug_b   # the inputs you passed
inter.status                 # a known label, "unknown rating", or "" for no entry
inter.unknown_rating         # the raw text of a rating that is not classified
inter.conflict               # all labels, when TripSit sent different ones
inter.definition             # what the status means
inter.note                   # pair-specific note
inter.color, inter.emoji     # presentation hints from TripSit
inter.found                  # True only for a known label
```

Each call queries TripSit live (no caching), so it honours the transport delay.
A result has one of three cases. No case states that a pair is without risk.

- Known rating: `found` is `True` and `status` is the label.
- Rating that the library does not know: `found` is `False`, `status` is
  `"unknown rating"` and `unknown_rating` holds TripSit's text. Show that text,
  and say that it is not classified.
- No entry: `found` is `False` and `status` is `""`. TripSit gives no rating
  for the pair.

A response that reports an error or has another shape raises `TripSitError`.

## The category combo matrix

`category_matrix` rebuilds TripSit's category-by-category chart. Because the API
only resolves drug pairs, it picks one representative drug per category (see
`CATEGORY_EXEMPLARS`), queries every unordered category pair once, and relabels
each result with the category names.

```python
matrix = pytripsit.category_matrix()
for inter in matrix:
    print(f"{inter.category_a:>16} x {inter.category_b:<16} -> {inter.rating}")
```

On each returned `Interaction`:

- `category_a` / `category_b` hold the **category** names.
- `drug_a` / `drug_b` hold the **exemplar drugs** used to probe that pair.

### Options

```python
# Skip the diagonal (category against itself).
pairs = pytripsit.category_matrix(include_self=False)

# Override the exemplar drug for one or more categories.
custom = pytripsit.category_matrix(
    exemplars={"psychedelic": "psilocin", "stimulant": "amphetamine"},
)
```

The default exemplars:

```python
pytripsit.CATEGORY_EXEMPLARS
# {"psychedelic": "lsd", "stimulant": "mdma", "depressant": "alcohol", ...}
```

### Cost and rate limiting

`category_matrix` issues O(n²/2) live requests — one per unordered category pair.
TripSit rate-limits hard, so keep the transport delay generous before a full run:

```python
pytripsit.set_delay(3.0)
matrix = pytripsit.category_matrix()
```

Build a lookup table keyed by the category pair:

```python
table = {(i.category_a, i.category_b): i.status for i in matrix}
print(table[("psychedelic", "stimulant")])
```

---
[← Drugs](drugs.md) · [Home](README.md) · [Models →](models.md)
