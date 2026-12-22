# AGENTS.md — pytripsit

Python client for the TripSit open drug/interaction JSON API
(`https://tripbot.tripsit.me/api/tripsit/`, no API key). Wraps the `getAllDrugs`
and `getInteraction` endpoints in typed dataclasses with a polite, rate-limited
HTTP transport (an `unblock_requests` `CloudflareSession`, with a `curl-cffi`
impersonation fallback), derives the category combo matrix, and exports HF
datasets.

## Setup

```bash
pip install -e .
pip install -e ".[stealth]"   # adds curl-cffi transport
pip install -e ".[test]"      # adds pytest
```

Pure Python, requires Python >= 3.8. Hard runtime deps: `requests`,
`unblock_requests`; `curl-cffi` is an optional stealth backend.

## Test

```bash
pytest                # offline (fixture-stubbed transport)
pytest -m live        # one live smoke test against the real API
```

Offline tests stub `pytripsit.transport` with saved JSON fixtures under
`tests/fixtures/`; no network call is made. `tests/conftest.py` monkeypatches
`get_json` / `get_interaction_json` and clears the in-process drug cache.

## Lint/Typecheck

No linter or type-checker is configured. Source uses
`from __future__ import annotations` and `typing` hints throughout.

## Layout

- `pytripsit/__init__.py` — public API surface; re-exports transport, models, api, ids.
- `pytripsit/transport.py` — single shared HTTP session with throttling (`set_delay`, default 2s), `unblock_requests` `CloudflareSession` with `curl-cffi` fallback, `get_json` / `get_interaction_json`. `use_requests(True)` forces plain `requests`; `reset_session()` drops the cached session.
- `pytripsit/models.py` — `Drug`, `Interaction` dataclasses. Each has `as_dict` and `from_api(...)`.
- `pytripsit/api.py` — `get_all_drugs`, `get_all_drugs_map`, `get_drug`, `get_interaction`, `categories`, `category_matrix`, `CATEGORY_EXEMPLARS`. The drug list is cached in-process; `refresh=True` re-fetches.
- `pytripsit/ids.py` — `drug_to_extra` / `id_from_url` / `factsheet_url` / `normalize_substance` / `xref_keys`: emit a flat `extra` dict (keys namespaced `tripsit_`) and produce normalised join keys for the sibling corpora.
- `pytripsit/_clean.py` — internal string cleaning / slug / unit-format helpers.
- `pytripsit/dataset.py` — `iter_rows` / `export_jsonl` / `export_all` + a `pytripsit-dataset` CLI. Configs: `drugs`, `combos`.
- `examples/` — runnable one-call scripts; `docs/` — usage docs.

## Conventions (org hard rules)

- Branches: work on `dev`, stable on `master`. Never use `main`. `dev` is the GitHub default branch.
- Never edit `pytripsit/version.py`; gh-automations bumps semver from conventional-commit prefixes.
- New repos are private by default.
- Commit identity: JarbasAi <jarbasai@mailfence.com>.
- Reference `OpenVoiceOS/gh-automations` reusable workflows at `@dev`.
- No Neon / `neon-*` references.
- No meta-commentary in code/docs/commits/PRs.

## Gotchas

- The `getInteraction` endpoint takes *drug* slugs/aliases as PATH params, not
  category names. The category combo matrix (`category_matrix`) probes each
  category pair with one exemplar drug from `CATEGORY_EXEMPLARS`.
- `Interaction(found=False)` means that no rating is known: there is no entry, or
  the rating text is in `unknown_rating`. It never means that a pair is without
  risk. An error response raises `TripSitError`.
- Throttling is process-global state in `transport.py` (`_min_delay`, shared
  `_session`); `set_delay` / `reset_session` / `use_requests` mutate module globals.
- `category_matrix` issues O(n^2/2) live requests; keep `set_delay` generous —
  TripSit returns `429` readily.
