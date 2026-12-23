# pytripsit

Python client for the TripSit JSON API of drug factsheets and pair ratings.

## Map

| Path | Holds |
| :--- | :--- |
| `pytripsit/api.py` | Lookup, pair ratings, category matrix |
| `pytripsit/models.py` | `Drug`, `Interaction`, `TripSitError`, the known ratings |
| `pytripsit/transport.py` | Shared session and request delay |
| `pytripsit/ids.py` | Identifiers and join keys |
| `pytripsit/dataset.py` | JSONL export and the `pytripsit-dataset` command |
| `tests/` | Offline tests with saved responses, and a test marked `live` |
| `examples/` | Scripts that reach the service |
| `docs/fixtures/` | Synthetic responses for the examples of the docs |

## Commands

```bash
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow -e ".[test]"
pytest tests/ -q -m "not live"
git clone https://github.com/LeMetadatarr/.github ../.github  # once
python ../.github/scripts/check_examples.py
```

CI checks the examples with `.github/workflows/docs.yml`, which calls the checker of [LeMetadatarr/.github](https://github.com/LeMetadatarr/.github).

## Rules

- Tests and docs checks send no request to TripSit.
- Docs examples use invented substances. Write no amount, rating or advice of your own.
- State a fact about a substance only from TripSit, and name TripSit.
- `set_delay`, `use_requests` and `reset_session` change module globals.
- `get_interaction` takes drug names, not category names.
- No text or code may treat a missing entry or an unknown rating as "safe".
- Never edit `pytripsit/version.py` or `CHANGELOG.md`. The release workflows write them.
