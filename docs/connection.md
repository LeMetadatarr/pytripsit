# Connection and errors
<!-- agent-hint
covers: the request delay, the session, proxy, timeout and errors
source: pytripsit/transport.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: index.md
-->

This page sets how pytripsit reaches `https://tripbot.tripsit.me/api/tripsit/`. The example uses [synthetic responses](fixtures/README.md).

## Example

```python
import requests
import pytripsit

pytripsit.set_delay(5)
try:
    pytripsit.get_interaction("exampline", "limited")
except requests.HTTPError as error:
    print(error.response.status_code)
```

```text
429
```

## Delay

The default time between requests is 2 seconds. `set_delay(seconds)` changes it for the whole process. pytripsit does not retry.

## Session

All requests use one session: an `unblock_requests.CloudflareSession`, which can pass bot checks of a site. Check that TripSit permits your use. The client sends a `User-Agent` header of the Firefox browser.

| Task | Code |
| :--- | :--- |
| Set a proxy | `pytripsit.transport.get_session().proxies.update({"https": "http://127.0.0.1:3128"})` |
| Change the `User-Agent` | `pytripsit.transport.get_session().headers["User-Agent"] = "my-app/1.0"` |
| Use plain `requests` | `pytripsit.use_requests(True)` |
| Start a new session | `pytripsit.reset_session()` |

`use_requests` and `reset_session` drop the settings of the old session. The `stealth` extra installs `curl-cffi`, which lets the session imitate the TLS of a browser:

```bash
uv pip install --prerelease=allow ".[stealth]"
```

pytripsit sets no time limit on a request ([issue 11](https://github.com/LeMetadatarr/pytripsit/issues/11)).

## Errors

| Error | Cause |
| :--- | :--- |
| `requests.HTTPError` | HTTP status 400 or higher, such as 429 for too many requests |
| `RuntimeError` | The server sent a challenge page or a block page |
| `requests.ConnectionError` | Network failure without `curl-cffi` |
| `ValueError` | The response is not JSON |

pytripsit does not read the `err` field of a response with HTTP status 200. `get_all_drugs` then returns an empty list when the response has no data.

---
[← Datasets](dataset.md) · [Home](index.md)
