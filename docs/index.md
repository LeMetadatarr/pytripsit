# pytripsit documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep -o '([a-z0-9-]*\.md)' docs/index.md | tr -d '()' | sort -u)
see: ../README.md
-->

pytripsit reads TripSit drug factsheets and pair ratings into Python objects.

To install the library, see the [quickstart](../README.md#quickstart).

## Pages

| Page | What you get there |
| :--- | :--- |
| [Factsheets](drugs.md) | Look up a drug, its fields and identifiers |
| [Pair ratings](interactions.md) | A pair of drugs, the category matrix and their limits |
| [Models](models.md) | The fields of `Drug` and `Interaction` |
| [Datasets](dataset.md) | The JSONL export and its fields |
| [API reference](reverse-engineering.md) | The routes of the TripSit API |
| [Connection and errors](connection.md) | Delay, session, proxy, timeout, errors |
