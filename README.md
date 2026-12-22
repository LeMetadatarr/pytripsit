# pytripsit
<!-- agent-hint
covers: what pytripsit is, the terms of TripSit, how to install it and one first request
source: pytripsit/api.py, pytripsit/dataset.py, pytripsit/transport.py, pyproject.toml
generated: no
verify: python ../.github/scripts/check_examples.py
see: docs/index.md
-->

pytripsit is a Python client for the JSON API of [TripSit](https://tripsit.me) at `tripbot.tripsit.me`. It reads the drug factsheets and the rating of a pair of drugs, and it writes them to JSONL files. The API needs no key.

pytripsit returns what TripSit sends. It does not check the data, and it gives no medical advice. It has no call to search by effect.

## Terms of TripSit

The [TripSit Terms of Service](https://tripsit.me/terms) apply to "this site, and any other site owned and operated by TripSit (TripSit.me)". They state:

- "Do not use any robot, spider, other automatic devices, or manual process to monitor or copy our website or the content."
- "Do not use the content on this website for unapproved commercial exploitation."
- "Including decompiling, reverse engineering, disassembling, renting, leasing, loaning, selling, sublicensing, or creating derivative works from the website or the content."
- "Including copying, modifying, reproducing, republishing, distributing, displaying, or transmitting for commercial purposes all or any portion of the website."
- "Do not intentionally overload any of our systems."
- "Any unauthorized use of the website or its content is prohibited."

The [TripSit drugs database](https://github.com/TripSit/drugs) on GitHub holds the factsheets and the combination chart. It has the [PolyForm Noncommercial License 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0). Its notice is "Required Notice: Copyright TripSit (https://tripsit.me)".

This client sends automated requests and copies content. Ask TripSit for permission before you use it against the service. The terms name no contact for requests for permission.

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

A missing rating never means "safe". If `found` is `False`, or `status` is empty, TripSit gave no rating.

## Related

[pyerowid](https://github.com/LeMetadatarr/pyerowid) and [pypsychonaut](https://github.com/LeMetadatarr/pypsychonaut) are clients for Erowid and PsychonautWiki. The [normalised name](docs/drugs.md#identifiers) is the join key.

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Documentation index](docs/index.md) | The reading order |
| [Factsheets](docs/drugs.md) | Look up a drug, its fields and identifiers |
| [Pair ratings](docs/interactions.md) | A pair of drugs, the category matrix and their limits |
| [Datasets](docs/dataset.md) | The JSONL export and its fields |
| [Connection and errors](docs/connection.md) | Delay, session, proxy, timeout, errors |

## License

The code is Apache-2.0. The licence does not cover TripSit data.
