"""Name lookup and request timeout. All data is invented."""
import socket
import time

import pytest
import requests

import pytripsit
from pytripsit import api, transport


@pytest.fixture
def drugs(monkeypatch):
    def install(mapping):
        monkeypatch.setattr(transport, "get_json",
                            lambda path: {"err": None, "data": [mapping]})
        monkeypatch.setattr(api, "_drug_cache", None)
        monkeypatch.setattr(api, "_alias_index", None)
    return install


def _slug(name):
    drug = pytripsit.get_drug(name)
    return drug and drug.slug


@pytest.mark.parametrize("name", ["2xtest", "2X-Test", "2 x.test", "(2x) test"])
def test_punctuation_is_ignored(drugs, name):
    drugs({"2x-test": {"pretty_name": "2X-Test"}})
    assert _slug(name) == "2x-test"


@pytest.mark.parametrize("name", ["abc", "a.b.c"])
def test_name_that_fits_two_drugs_is_not_guessed(drugs, name):
    drugs({"one": {"aliases": ["a-bc"]}, "two": {"aliases": ["ab-c"]}})
    assert _slug(name) is None


def test_alias_shared_by_two_drugs_is_not_guessed(drugs):
    drugs({"one": {"aliases": ["dust"]}, "two": {"aliases": ["dust"]}})
    assert _slug("dust") is None


@pytest.mark.parametrize("name", ["beta", "Be-ta"])
def test_slug_wins_over_the_alias_of_another_drug(drugs, name):
    drugs({"alpha": {"aliases": ["beta"]}, "beta": {"name": "beta"}})
    assert _slug(name) == "beta"


def test_exact_punctuation_picks_between_close_names(drugs):
    drugs({"a-bc": {"name": "a-bc"}, "ab-c": {"name": "ab-c"}})
    assert (_slug("a-bc"), _slug("ab-c"), _slug("abc")) == ("a-bc", "ab-c", None)


@pytest.mark.parametrize("name", ["xyz", "-", ""])
def test_greek_letter_and_empty_name_do_not_match(drugs, name):
    drugs({"α-xyz": {"name": "α-xyz"}})
    assert _slug(name) is None


@pytest.fixture
def silent_server(monkeypatch):
    """A local server that accepts the connection and never answers."""
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(8)
    monkeypatch.setattr(transport, "API_URL",
                        "http://127.0.0.1:%d" % server.getsockname()[1])
    monkeypatch.setattr(transport, "TIMEOUT", 0.5, raising=False)
    monkeypatch.setattr(transport, "_min_delay", 0.0)
    monkeypatch.setattr(transport, "_session", None)
    monkeypatch.setattr(transport, "_force_requests", False)
    for var in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
                "http_proxy", "https_proxy", "all_proxy"):
        monkeypatch.delenv(var, raising=False)
    yield
    server.close()


@pytest.mark.parametrize("plain", [True, False], ids=["requests", "default"])
def test_silent_server_times_out(silent_server, monkeypatch, plain):
    monkeypatch.setattr(transport, "_force_requests", plain)
    # Without the fix, requests would wait for ever: the guard ends the test.
    guard = _alarm(8)
    start = time.monotonic()
    try:
        with pytest.raises(requests.exceptions.RequestException):
            transport.get_json("getAllDrugs")
    finally:
        guard()
    assert time.monotonic() - start < 5


def _alarm(seconds):
    import signal

    def ring(signum, frame):
        raise AssertionError("the request did not time out")

    if not hasattr(signal, "SIGALRM"):
        return lambda: None
    old = signal.signal(signal.SIGALRM, ring)
    signal.alarm(seconds)

    def stop():
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)
    return stop
