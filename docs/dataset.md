# Dataset
<!-- agent-hint
covers: how to write factsheets and pair ratings to JSONL and what each row holds
source: pytripsit/dataset.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: index.md
-->

`pytripsit.dataset` builds HF-publishable datasets from the TripSit corpus. Rows
are flat JSON dicts emitted lazily, so you can stream straight to disk without
holding the corpus in memory.

> The data is © TripSit, redistributed here as a structured substance-name
> lexicon and entity dataset. See [`PROVENANCE.md`](../PROVENANCE.md).

## Configs

| Config | Source | One row per |
| --- | --- | --- |
| `drugs` | `get_all_drugs()` | factsheet |
| `combos` | `category_matrix()` | category pair |

`CONFIGS == ("drugs", "combos")`.

### `drugs` row

`slug`, `pretty_name`, `aliases`, `categories`, `summary`, `dose`, `dose_note`,
`duration`, `onset`, `after_effects`, `duration_by_roa`, `onset_by_roa`,
`after_effects_by_roa`, `properties`, `links`, `xref`, `url`.

### `combos` row

`category_a`, `category_b`, `drug_a`, `drug_b`, `status`, `definition`, `note`,
`color`, `found`, `unknown_rating`, `conflict`.

A `combos` row with `found` false holds no known rating. That is not a statement
that the pair is safe. A rating that the library does not know has its text in
`unknown_rating`. A file from an earlier version of the library can mark a pair
without a rating as found, so export it again. A `drugs` file from a version
before 0.0.6a1 has no times per route, and can hold a unit without a number.

## Python API

```py
from pytripsit import dataset

# Lazily yield rows (handy with a limit for validation).
for row in dataset.iter_rows("drugs", limit=5):
    print(row["slug"], row["categories"])

# Stream one config to JSONL; returns the row count written.
n = dataset.export_jsonl("drugs", "drugs.jsonl")
print(n, "rows")

# combos accepts an exemplar override (forwarded to category_matrix).
dataset.export_jsonl("combos", "combos.jsonl",
                     exemplars={"psychedelic": "psilocin"})

# Export every config into a directory; returns {config: count}.
counts = dataset.export_all("tripsit_dataset")
```

`iter_rows` raises `ValueError` for an unknown config.

## CLI

The package installs a `pytripsit-dataset` entry point (and is runnable as
`python -m pytripsit.dataset`):

```bash
pytripsit-dataset drugs --out drugs.jsonl --limit 10
pytripsit-dataset combos --out combos.jsonl --delay 3
pytripsit-dataset all --out tripsit_dataset
```

| Flag | Effect |
| --- | --- |
| `config` | `drugs`, `combos`, or `all` (positional). |
| `--out` | Output `.jsonl` file (or directory for `all`). |
| `--limit` | Cap rows (validation). |
| `--delay` | Seconds between HTTP requests (TripSit rate-limits). |
| `--quiet` | Suppress progress output. |

The `combos` config issues O(n²/2) live requests. Pass a generous `--delay`.


---
[← Prev](models.md) · [Home](index.md) · [Next →](reverse-engineering.md)
