---
name: pytripsit
description: Read TripSit drug factsheets and pair ratings with the pytripsit library. Needs permission from TripSit, because its terms forbid automated copying.
---
# pytripsit

## Before you use it

The [TripSit Terms of Service](https://tripsit.me/terms) state: "Do not use any robot, spider, other automatic devices, or manual process to monitor or copy our website or the content." An agent must not send requests to TripSit without permission from TripSit. Read the [terms in the README](README.md#terms-of-tripsit).

## Install

`pytripsit` is not on PyPI. Install from a clone, with Python 3.11 or later.

```bash
git clone https://github.com/LeMetadatarr/pytripsit
cd pytripsit
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow .
```

## Calls

| Call | Returns |
| :--- | :--- |
| `get_drug(name_or_alias)` | `Drug`, or `None` |
| `get_all_drugs()`, `get_all_drugs_map()` | All factsheets |
| `get_interaction(drug_a, drug_b)` | `Interaction` for one pair |
| `categories()` | Category names |
| `category_matrix()` | Ratings of one example pair for each pair of categories |

The pages [Factsheets](docs/drugs.md) and [Pair ratings](docs/interactions.md) give the fields and the limits.

## How to report results

- Name TripSit as the source.
- Report amounts, times and ratings as TripSit writes them. Add no advice of your own.
- If `found` is `False`, or `status` is empty, say that TripSit gave no rating. That is not a statement that the pair is safe.
- A missing field means that the response had no such field.
- `None` from `get_drug` never means "safe", and it does not mean that TripSit does not know the substance. A server error can cause it.
- A row of `category_matrix` rates two example drugs, not two categories.
