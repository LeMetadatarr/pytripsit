# Provenance

## Source

All data is fetched from the [TripSit](https://tripsit.me) open JSON API:

- Base: `https://tripbot.tripsit.me/api/tripsit/`
- `getAllDrugs` — every drug factsheet, keyed by slug.
- `getInteraction/<drugA>/<drugB>` — the interaction between a drug pair.

No API key is required. The API is public and key-less.

## What this client derives

- **drugs** — the factsheet corpus, normalised into `Drug` records.
- **combos** — the category-by-category combo matrix, derived by probing each
  unordered category pair with one exemplar drug per category (the TripSit API
  resolves drug pairs, not category names).

## Cross-reference

TripSit slugs are the anchor that joins a substance onto the harm-reduction
sibling corpora (`pyerowid`, `pypsychonaut` / PsychonautWiki) and the
`metadatarr` substance namespace. The shared join value is the normalised
substance name (lower-case, no punctuation); see `pytripsit/ids.py`.

## Rights

The factsheet and interaction content is © TripSit and its contributors,
redistributed here for harm-reduction purposes. This client and its dataset
builders are licensed Apache-2.0; the underlying data remains the property of
TripSit. Respect TripSit's rate limits — the transport throttles to a courteous
default gap.
