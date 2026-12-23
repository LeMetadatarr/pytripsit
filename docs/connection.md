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

All requests use one session: an `unblock_requests.CloudflareSession`, which can pass bot checks of a site. The client sends a `User-Agent` header of the Firefox browser.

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

Each request has a time limit of 30 seconds. Set `pytripsit.transport.TIMEOUT` to change it.

The session never takes an answer from a web archive. With `UNBLOCK_REQUESTS_TRANSPORT=wayback` in the environment, each request raises `TripSitError`, unless you use plain `requests`.

## Errors

| Error | Cause |
| :--- | :--- |
| `requests.HTTPError` | HTTP status 400 or higher, such as 429 for too many requests |
| `pytripsit.TripSitError` | The answer holds an error or no usable data, or the environment asks for a web archive |
| `pytripsit.AmbiguousDrugName` | A name of `get_drug` fits more than one drug |
| `RuntimeError` | The server sent a challenge page or a block page. `TripSitError` is a subclass of `RuntimeError` |
| `requests.ConnectionError`, `requests.Timeout` | Network failure or time limit without `curl-cffi`. With it, the classes are those of `curl_cffi` |
| `ValueError` | The response is not JSON |

A request that raises gave no rating. Do not read it as "no entry" or as "safe".

---
[← Prev](reverse-engineering.md) · [Home](index.md)
