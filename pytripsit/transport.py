"""HTTP transport for the TripSit public JSON API.

TripSit exposes an open JSON API at ``https://tripbot.tripsit.me/api/tripsit/``
that requires no API key. This module handles the HTTP session, polite rate
limiting (TripSit rate-limits aggressively — keep the delay generous), and an
optional ``curl-cffi`` browser-impersonation fallback for environments where
plain ``requests`` is blocked.

Endpoints used:

- ``getAllDrugs`` — every factsheet keyed by slug.
- ``getInteraction/<drugA>/<drugB>`` — PATH params, not a query string. Inputs
  are drug slugs/aliases; category names are not accepted.
"""
from __future__ import annotations

import os
import time
from typing import Any, Optional
from urllib.parse import quote

from pytripsit.models import TripSitError

BASE_URL = "https://tripbot.tripsit.me"
API_URL = "https://tripbot.tripsit.me/api/tripsit"

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64; rv:120.0) Gecko/20100101 Firefox/120.0"
    ),
    "Accept": "application/json",
}

_session: Optional[Any] = None
_last_request: float = 0.0
# TripSit rate-limits hard; default to a courteous gap between calls.
_min_delay: float = 2.0
_force_requests: bool = False
#: Seconds to wait for the server before a request fails.
TIMEOUT: float = 30.0


def set_delay(seconds: float) -> None:
    """Set the minimum delay between HTTP requests (default: 2.0 s).

    TripSit returns ``429 Too many requests`` readily; do not lower this below
    ~2 s for bulk interaction crawls.
    """
    global _min_delay
    _min_delay = max(0.0, seconds)


def use_requests(enabled: bool = True) -> None:
    """Force the plain ``requests`` backend instead of ``CloudflareSession``.

    Useful for test recording, since vcr-style tools can only intercept
    ``requests``. Resets any existing session.
    """
    global _force_requests
    _force_requests = enabled
    reset_session()


def _make_session() -> Any:
    if _force_requests:
        import requests

        session = requests.Session()
        session.headers.update(_HEADERS)
        return session
    try:
        from unblock_requests import CloudflareSession

        # An archived copy of a rating must not pass for the current one.
        session = CloudflareSession(wayback_fallback=False)
        session.headers.update(_HEADERS)
        return session
    except ImportError:
        pass
    try:
        import curl_cffi.requests as cffi_requests  # type: ignore
        from curl_cffi import BrowserType

        supported = {e.value for e in BrowserType}
        for candidate in ("firefox120", "firefox135", "chrome124", "chrome136"):
            if candidate in supported:
                impersonate = candidate
                break
        else:
            impersonate = next(iter(supported))
        session = cffi_requests.Session(impersonate=impersonate)
        session.headers.update(_HEADERS)
        return session
    except ImportError:
        import requests

        session = requests.Session()
        session.headers.update(_HEADERS)
        return session


def get_session() -> Any:
    global _session
    if _session is None:
        _session = _make_session()
    return _session


def reset_session() -> None:
    """Force a new HTTP session on the next request."""
    global _session
    _session = None


def _throttle() -> None:
    global _last_request
    elapsed = time.time() - _last_request
    if elapsed < _min_delay:
        time.sleep(_min_delay - elapsed)
    _last_request = time.time()


def get_json(path: str) -> Any:
    """GET a TripSit API endpoint and return the decoded JSON.

    Args:
        path: API path relative to ``/api/tripsit`` (e.g. ``"getAllDrugs"`` or
            ``"getInteraction/LSD/MDMA"``). Path segments are passed verbatim;
            callers needing escaping should use :func:`get_interaction_json`.

    Returns:
        The decoded JSON body (``dict``).

    Raises:
        requests.HTTPError: on non-2xx HTTP responses (including ``429``).
        TripSitError: the environment asks for archived copies.
    """
    mode = os.environ.get("UNBLOCK_REQUESTS_TRANSPORT", "").strip().lower()
    if mode == "wayback" and not _force_requests:
        raise TripSitError(
            "UNBLOCK_REQUESTS_TRANSPORT=wayback would answer from a web archive, "
            "and an old rating can be wrong. Unset the variable.")
    _throttle()
    session = get_session()
    url = f"{API_URL}/{path.lstrip('/')}"
    resp = session.get(url, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def get_interaction_json(drug_a: str, drug_b: str) -> Any:
    """GET ``getInteraction/<drugA>/<drugB>`` with URL-escaped path segments."""
    a = quote(str(drug_a), safe="")
    b = quote(str(drug_b), safe="")
    return get_json(f"getInteraction/{a}/{b}")
