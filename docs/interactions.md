# Pair ratings
<!-- agent-hint
covers: how to get the TripSit rating of two drugs, the category matrix and the limits
source: pytripsit/api.py, pytripsit/models.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: dataset.md
-->

This page gets the rating that TripSit gives a pair of drugs. The examples use [synthetic responses](fixtures/README.md) with invented ratings.

## Example

```python
import pytripsit

pair = pytripsit.get_interaction("exampline", "2x-test")
print(pair.status, "|", pair.note, "|", pair.found)
print(pytripsit.get_interaction("exampline", "nothing").found)
empty = pytripsit.get_interaction("exampline", "empty")
print(repr(empty.status), empty.found)
```

```text
Caution | Invented note. | True
False
'' True
```

`get_interaction` sends one request for each call. It returns `found=False` when the response item holds `err`. A response with an empty `data` list gives `found=True` and an empty `status` ([issue 9](https://github.com/LeMetadatarr/pytripsit/issues/9)). Treat an empty `status` as "no answer", not as "no risk".

## Fields of `Interaction`

| Field | Content |
| :--- | :--- |
| `drug_a`, `drug_b` | The names that you gave |
| `status` | The rating text of TripSit |
| `definition`, `note` | Text of TripSit about the rating and about the pair |
| `category_a`, `category_b` | The names that TripSit sends back. The matrix replaces them with category names |
| `color`, `emoji`, `thumbnail`, `source` | Display values and the source text |
| `found` | `False` for a pair with an error item |

## Rating texts

`status` is the text that TripSit sends. Texts that this project recorded are `Low Risk & Synergy`, `Low Risk & No Synergy`, `Low Risk & Decrease`, `Caution`, `Unsafe`, `Dangerous` and `Serotonin Syndrome`. The list can be incomplete, so do not treat another text as a low risk.

## Category matrix

```python
import pytripsit

pytripsit.set_delay(2)
rows = pytripsit.category_matrix({"psychedelic": "2x-test", "stimulant": "exampline"})
for row in rows:
    print(row.category_a, row.category_b, row.drug_a, row.drug_b, row.status)
```

```text
psychedelic psychedelic 2x-test 2x-test Low Risk & Synergy
psychedelic stimulant 2x-test exampline Caution
stimulant stimulant exampline exampline Low Risk & Synergy
```

`category_matrix` is not the TripSit combination chart. The API rates pairs of drugs, so the function asks for one example drug of each category. A row is the rating of that pair only. It says nothing about the other drugs of the two categories.

`CATEGORY_EXEMPLARS` holds the default example drugs. An argument replaces the whole table. `include_self=False` leaves out the pairs of a category with itself. The default table gives one request for each of its pairs.

---
[← Factsheets](drugs.md) · [Home](index.md) · [Next →](dataset.md)
