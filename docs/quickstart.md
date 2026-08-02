# Quickstart

`pytripsit` is a typed Python client for the [TripSit](https://tripsit.me) open
drug/interaction JSON API. TripSit publishes drug and substance factsheets and a
drug-combination chart through a key-less JSON API. This client wraps the
`getAllDrugs` and `getInteraction` endpoints into dataclasses, derives the
category combo matrix, and exports HF-ready datasets — a substance-name
lexicon and entity dataset useful for ASR and NER training.

## Install

```bash
pip install -e .
pip install -e ".[stealth]"   # adds the curl-cffi impersonation backend
pip install -e ".[test]"      # adds pytest
```

The package is pure Python and requires Python >= 3.8. The hard runtime
dependencies are `requests` and `unblock_requests`. `curl-cffi` is an optional
stealth fallback.

## First calls

```python
import pytripsit

# Every factsheet, cached in-process after the first fetch.
drugs = pytripsit.get_all_drugs()
print(len(drugs), "factsheets")

# Look up one drug by slug, pretty name, or alias (case/punct-insensitive).
lsd = pytripsit.get_drug("acid")
print(lsd.name, lsd.categories)
print(lsd.dose)        # {RoA: {tier: dose_string}}
print(lsd.duration, lsd.onset)

# Interaction between two drugs (queried live each call).
inter = pytripsit.get_interaction("lsd", "mdma")
print(inter)           # "lsd + mdma: Low Risk & Synergy"
print(inter.status, inter.note)
```

## Public API surface

Everything below is importable straight from the `pytripsit` package root.

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `get_all_drugs(refresh=False)` | function | List of every `Drug`, cached in-process. |
| `get_all_drugs_map(refresh=False)` | function | `{slug: Drug}` mapping. |
| `get_drug(name_or_alias, refresh=False)` | function | One `Drug` or `None`. |
| `get_interaction(drug_a, drug_b)` | function | `Interaction` for a drug pair (live). |
| `categories(refresh=False)` | function | Sorted distinct categories in the corpus. |
| `category_matrix(exemplars=None, *, include_self=True)` | function | The category × category combo matrix. |
| `CATEGORY_EXEMPLARS` | dict | Default `{category: drug_slug}` map. |
| `Drug`, `Interaction` | dataclass | Typed records (see [models](models.md)). |
| `drug_to_extra`, `id_from_url`, `factsheet_url`, `normalize_substance`, `xref_keys` | function | Cross-reference helpers (see [ids](ids.md)). |
| `set_delay`, `reset_session`, `get_json`, `use_requests`, `transport` | transport | HTTP plumbing. |

## Rate limiting

TripSit rate-limits aggressively and returns `429 Too many requests` readily.
The transport throttles to a default 2-second gap between requests. Do not lower
it for bulk interaction crawls:

```python
pytripsit.set_delay(3.0)   # be even more courteous for big combo runs
```

## Next steps

- [Drugs](drugs.md): fetching and inspecting factsheets.
- [Interactions & combos](interactions.md): drug pairs and the category matrix.
- [Models](models.md): the `Drug` and `Interaction` dataclasses.
- [IDs & cross-reference](ids.md): bridging into the sibling corpora.
- [Dataset](dataset.md): HF configs and JSONL export.

---
[Home](README.md) · [Drugs →](drugs.md)
