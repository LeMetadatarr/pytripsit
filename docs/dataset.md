# Datasets
<!-- agent-hint
covers: how to write factsheets and pair ratings to JSONL and what each row holds
source: pytripsit/dataset.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: connection.md
-->

This page writes TripSit data to JSONL files. The examples use [synthetic responses](fixtures/README.md).

## Terms

The [terms of TripSit](../README.md#terms-of-tripsit) forbid robots that copy the content. The source database has a noncommercial licence. Get permission from TripSit before you make or publish a dataset. Keep the copyright notice with each copy.

## Example

```python
from pytripsit import dataset

print(dataset.export_jsonl("drugs", "drugs.jsonl", limit=1))
for row in dataset.iter_rows("drugs", limit=1):
    print(row["slug"], row["xref"], row["url"])
```

```text
1
exampline ['exampline', 'ex1', 'sampledust'] https://drugs.tripsit.me/exampline
```

## Command line

```bash
pytripsit-dataset drugs --out drugs.jsonl --limit 10
pytripsit-dataset combos --out combos.jsonl --delay 3
pytripsit-dataset all --out tripsit_dataset
```

| Option | Default | Effect |
| :--- | :--- | :--- |
| `drugs`, `combos` or `all` | required | What to export |
| `--out` | `<config>.jsonl`, or the folder `tripsit_dataset` | Output |
| `--limit N` | no limit | Write at most `N` rows. `all` ignores it |
| `--delay SECONDS` | `2` | Time between requests |
| `--quiet` | off | No progress text |

`--limit` cuts the rows only. The `combos` export sends all its requests first.

## Rows

| Config | Fields |
| :--- | :--- |
| `drugs` | `slug`, `pretty_name`, `aliases`, `categories`, `summary`, `dose`, `dose_note`, `duration`, `onset`, `after_effects`, `properties`, `links`, `xref`, `url` |
| `combos` | `category_a`, `category_b`, `drug_a`, `drug_b`, `status`, `definition`, `note`, `color`, `found` |

A `combos` row rates two example drugs, not two categories. A row with `found` false or an empty `status` holds no rating, and that never means "safe". See [Category matrix](interactions.md#category-matrix).

`export_all(out_dir)` writes both files and returns the row counts. `iter_rows` raises `ValueError` for another config name. An export has no checkpoint, and a new run replaces the file.

---
[← Pair ratings](interactions.md) · [Home](index.md) · [Next →](connection.md)
