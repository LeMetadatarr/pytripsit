# pytripsit

Typed Python client for the [TripSit](https://tripsit.me) open drug/interaction
JSON API, plus an HF dataset builder.

TripSit publishes drug and substance factsheets and a drug-combination chart
through a key-less JSON API. `pytripsit` wraps the `getAllDrugs` and
`getInteraction` endpoints into dataclasses, derives the category combo matrix,
and exports HF-ready datasets — a substance-name lexicon and entity dataset
useful for ASR and NER training.

## Install

```bash
pip install -e .
pip install -e ".[stealth]"   # adds the curl-cffi impersonation backend
pip install -e ".[test]"      # adds pytest
```

Pure Python, requires Python >= 3.8. Hard runtime deps: `requests`,
`unblock_requests`. `curl-cffi` is an optional stealth fallback.

## Usage

```python
import pytripsit

drugs = pytripsit.get_all_drugs()              # every factsheet (cached)
lsd = pytripsit.get_drug("acid")               # by slug / name / alias -> Drug | None
inter = pytripsit.get_interaction("lsd", "mdma")
print(inter)                                   # "lsd + mdma: Low Risk & Synergy"

matrix = pytripsit.category_matrix()           # category x category combo chart
```

See [`docs/`](docs/README.md) for the full guide, and [`examples/`](examples) for
runnable scripts. The reverse-engineered API reference (routes, parameters, and
response fields) lives in [`docs/reverse-engineering.md`](docs/reverse-engineering.md).

## Dataset

```bash
pytripsit-dataset drugs  --out drugs.jsonl
pytripsit-dataset combos --out combos.jsonl --delay 3
pytripsit-dataset all    --out tripsit_dataset
```

There are two configs: `drugs` (one row per factsheet) and `combos` (the category
combo matrix). See [`docs/dataset.md`](docs/dataset.md) and [`PROVENANCE.md`](PROVENANCE.md).

## Rate limiting

TripSit rate-limits aggressively (`429 Too many requests`). The transport
throttles to a default 2-second gap. Raise it for bulk combo crawls:

```python
pytripsit.set_delay(3.0)
```

## Related projects

- [pyerowid](https://github.com/LeMetadatarr/pyerowid) — Erowid substance data client, joins on the same normalised substance name.
- [pypsychonaut](https://github.com/LeMetadatarr/pypsychonaut) — PsychonautWiki substance data client, joins on the same normalised substance name.

## License

Apache-2.0. The TripSit data itself is © TripSit and redistributed here as a
structured substance-name lexicon and entity dataset. See
[`PROVENANCE.md`](PROVENANCE.md).
