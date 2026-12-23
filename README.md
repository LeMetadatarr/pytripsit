# pytripsit
<!-- agent-hint
covers: what pytripsit is, how to install it and one first request
source: pytripsit/api.py, pytripsit/dataset.py, pytripsit/transport.py, pyproject.toml
generated: no
verify: python ../.github/scripts/check_examples.py
see: docs/index.md
-->

pytripsit is a Python client for the JSON API of [TripSit](https://tripsit.me) at `tripbot.tripsit.me`. It reads the drug factsheets and the rating of a pair of drugs, and it writes them to JSONL files. The API needs no key.

pytripsit returns what TripSit sends. It does not check the data, and it gives no medical advice. It has no call to search by effect.

You are responsible for the [terms of TripSit](https://tripsit.me/terms).

## Install

You need Python 3.11 or later. Install from a clone, because `pytripsit` is not on PyPI.

```bash
git clone https://github.com/LeMetadatarr/pytripsit
cd pytripsit
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow .
```

## Quickstart

The output comes from [synthetic responses](docs/fixtures/README.md). The substance is invented.

```python
import pytripsit

drug = pytripsit.get_drug("sample dust")
print(drug.name, drug.categories, drug.duration)
print(pytripsit.get_interaction("exampline", "2x-test"))
```

```text
Exampline ['stimulant'] 1-2 hours
exampline + 2x-test: Caution
```

A missing rating never means "safe". `found` is `False` when TripSit has no entry for the pair, and when it sends a rating that the library does not know. See [Pair ratings](docs/interactions.md).

## Related

[pyerowid](https://github.com/LeMetadatarr/pyerowid) and [pypsychonaut](https://github.com/LeMetadatarr/pypsychonaut) are clients for Erowid and PsychonautWiki. The [normalised name](docs/drugs.md#identifiers) is the join key.

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Documentation index](docs/index.md) | The reading order |
| [Factsheets](docs/drugs.md) | Look up a drug, its fields and identifiers |
| [Pair ratings](docs/interactions.md) | A pair of drugs, the category matrix and their limits |
| [Models](docs/models.md) | The fields of `Drug` and `Interaction` |
| [Datasets](docs/dataset.md) | The JSONL export and its fields |
| [API reference](docs/reverse-engineering.md) | The routes of the TripSit API |
| [Connection and errors](docs/connection.md) | Delay, session, proxy, timeout, errors |

## License

The code is Apache-2.0. The licence does not cover TripSit data.
