# TripSit TripBot API: Reverse-Engineered Reference
<!-- agent-hint
covers: the routes and fields of the TripSit API
source: pytripsit/transport.py, pytripsit/models.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: index.md
-->

TripSit's TripBot JSON API (`https://tripbot.tripsit.me/api/tripsit/`) is
publicly accessible and key-less, but has no official specification. This
document records the route contract as recovered by inspecting live responses
and the TripSit source repositories on GitHub. All field names and envelope
shapes are derived from observation, not from published documentation.

---

## Base URL

```
https://tripbot.tripsit.me/api/tripsit/
```

No authentication. No API key. HTTPS only.

---

## Response envelope

Every endpoint returns a JSON object with two top-level keys:

```json
{
  "err": null,
  "data": [ ... ]
}
```

| Field | Type | Notes |
|-------|------|-------|
| `err` | `null` or `string` | Non-null string indicates an error from TripSit. |
| `data` | array | Payload. Length and element type vary by endpoint. |

---

## Endpoints

### `GET /getAllDrugs`

Returns every drug factsheet in the TripSit corpus.

**Full URL:** `https://tripbot.tripsit.me/api/tripsit/getAllDrugs`

**Parameters:** none.

**Response:** `data` is a single-element array whose only item is an object
mapping drug slugs (lower-case, hyphen-separated) to factsheet objects.

```json
{
  "err": null,
  "data": [
    {
      "lsd": { /* factsheet */ },
      "mdma": { /* factsheet */ },
      ...
    }
  ]
}
```

#### Factsheet object fields

| Field | Type | Notes |
|-------|------|-------|
| `name` | string | Canonical slug (same as the map key). |
| `pretty_name` | string | Human-readable name, e.g. `"LSD"`. |
| `aliases` | string[] | Alternative names / street names. |
| `categories` | string[] | e.g. `["psychedelic", "habit-forming"]`. |
| `properties` | object | Free-text fields, see below. |
| `formatted_dose` | object | `{RoA: {tier: "amount"}}`, see below. |
| `formatted_duration` | object | `{"_unit": "hours", "value": "9-14"}`. |
| `formatted_onset` | object | `{"_unit": "minutes", "value": "45-90"}`. |
| `formatted_aftereffects` | object | `{"_unit": "hours", "value": "12-24"}`. |
| `formatted_effects` | string[] | List of effect strings (not always present). |
| `dose_note` | string | Free-text dosing caveat. |
| `links` | object | `{label: url}`, for example Erowid or PiHKAL. |
| `sources` | object | `{"_general": ["citation …"]}`. |
| `combos` | object | Inline combo data keyed by partner slug (see note). |
| `pweffects` | object | PsychonautWiki effect links (not always present). |

The three time fields can hold a value for each route in place of `value`, such as
`{"_unit": "hours", "Oral": "4-8", "Rectal": "3-5"}`.

**`formatted_dose`** example (LSD):

```json
{
  "Oral": {
    "Light":  "50-100ug",
    "Common": "100-150ug",
    "Strong": "175-225ug",
    "Heavy":  "250ug+"
  }
}
```

Route-of-administration keys are title-cased (`"Oral"`, `"Insufflated"`,
`"Intravenous"`, `"Smoked"`, etc.). Dose tier keys are also title-cased
(`"Light"`, `"Common"`, `"Strong"`, `"Heavy"`, `"Threshold"`, ...).

**`properties`** common sub-keys (all string values, not always present):

`summary`, `effects`, `dose`, `onset`, `duration`, `after-effects`,
`half-life`, `avoid`, `aliases`, `categories`, `marquis`.

**`combos`** inline field (not used by this client): each key is a partner
drug slug. The value is `{"status": "<risk label>"}`. This duplicates
`getInteraction`, but it is pre-loaded with the full corpus, so no separate
request is needed for bulk processing.

---

### `GET /getInteraction/<drugA>/<drugB>`

Returns the TripSit interaction assessment for a drug pair.

**Full URL:** `https://tripbot.tripsit.me/api/tripsit/getInteraction/<drugA>/<drugB>`

**Path parameters:**

| Segment | Type | Notes |
|---------|------|-------|
| `drugA` | string | Drug slug or alias (URL-encoded). Case-insensitive in practice. |
| `drugB` | string | Drug slug or alias (URL-encoded). |

Category names (e.g. `"psychedelic"`) are **not** accepted. Only drug slugs
or aliases recognised by TripSit work.

**Response:** `data` is a single-element array whose only item is an
interaction object.

```json
{
  "err": null,
  "data": [
    {
      "result": "Low Risk & Synergy",
      "interactionCategoryA": "lsd",
      "interactionCategoryB": "mdma",
      "definition": "These drugs work together to cause an effect greater than the sum of its parts …",
      "thumbnail": "https://emojipedia-us.s3.dualstack.us-west-1.amazonaws.com/thumbs/120/samsung/320/up-right-arrow_2197-fe0f.png",
      "color": "DarkBlue",
      "emoji": "↗"
    }
  ]
}
```

#### Interaction object fields

| Field | Type | Notes |
|-------|------|-------|
| `result` | string | Risk label, see status vocabulary below. Also present as `status` in some response variants. |
| `interactionCategoryA` | string | Resolved slug for the first drug (not a category name despite the field name). |
| `interactionCategoryB` | string | Resolved slug for the second drug. |
| `definition` | string | Long-form description of the risk level. |
| `note` | string | Drug-pair-specific caveat (may be absent). |
| `color` | string | CSS-style colour name (e.g. `"DarkBlue"`, `"Yellow"`, `"Red"`). |
| `emoji` | string | Unicode emoji character. |
| `thumbnail` | string | URL to an emoji image. |
| `source` | string | Attribution string (may be absent). |

**Pair without an entry:** `data[0]` contains `{"err": true}`, or the `data`
array is empty. This client returns an `Interaction` with `found=False` and an
empty `status`.

#### Status vocabulary (risk labels)

TripSit's labels, as this client knows them. A response can hold another text,
which this client keeps in `unknown_rating`.

| Label | Colour |
|-------|--------|
| `Low Risk & Synergy` | DarkBlue |
| `Low Risk & No Synergy` | Blue |
| `Caution` | Yellow |
| `Unsafe` | Orange |
| `Dangerous` | Red |
| `Serotonin Syndrome` | Red |

The client also knows the label `Low Risk & Decrease`.

---

## Rate limiting

TripSit returns `429 Too Many Requests` readily. Empirically, a minimum
2-second gap between requests is reliable for bulk crawls. This client
defaults to 2 s (`pytripsit.set_delay(n)`).

---

## Transport notes

The endpoint is served behind Cloudflare. Plain `requests` succeeds in most
environments. `curl-cffi` browser impersonation (or `unblock_requests`) is
available as a fallback for environments where plain HTTPS is challenged.

---

## Source of this record

Routes and field shapes derived from:

- Live response inspection (see `tests/fixtures/`).
- The `tripsit/tripsit-api` and `TripSit/FactSheets` GitHub repositories.
- Community client implementations.

No official API specification exists as of the time of writing.


---
[← Prev](dataset.md) · [Home](index.md) · [Next →](connection.md)
