"""Name lookup and request timeout. All data is invented."""
import runpy
import socket
import sys
import time
from pathlib import Path

import pytest
import requests

import pytripsit
from pytripsit import api, dataset, transport


@pytest.fixture
def drugs(monkeypatch):
    def install(mapping):
        full = {slug: {"name": slug, "pretty_name": slug, "properties": {}, **fields}
                for slug, fields in mapping.items()}
        monkeypatch.setattr(transport, "get_json",
                            lambda path: {"err": None, "data": [full]})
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


def _candidates(name):
    with pytest.raises(pytripsit.AmbiguousDrugName) as error:
        pytripsit.get_drug(name)
    assert all(slug in str(error.value) for slug in error.value.candidates)
    return error.value.candidates


@pytest.mark.parametrize("name", ["abc", "a.b.c"])
def test_name_that_fits_two_drugs_lists_them(drugs, name):
    drugs({"one": {"aliases": ["a-bc"]}, "two": {"aliases": ["ab-c"]}})
    assert _candidates(name) == ("one", "two")


def test_alias_shared_by_two_drugs_lists_them(drugs):
    drugs({"two": {"aliases": ["dust"]}, "one": {"aliases": ["dust"]}})
    assert _candidates("dust") == ("one", "two")


@pytest.mark.parametrize("stored,query", [
    ("(+)-examine", "examine"),
    ("(+)-examine", "(-)-examine"),
    ("(−)-examine", "examine"),
    ("examine", "(+)-examine"),
    ("examine", "(-)-examine"),
    ("examine", "-examine"),
    ("examine+", "examine"),
    ("examine'", "examine"),
    ("examine-(-)", "examine"),
    ("1,4-examine", "14-examine"),
    ("2,5-examine", "25 examine"),
])
def test_a_sign_with_meaning_is_not_dropped(drugs, stored, query):
    drugs({stored: {}})
    assert _slug(query) is None


@pytest.mark.parametrize("stored,query", [
    ("(+)-examine", "(+)examine"),
    ("(-)-examine", "( - ) examine"),
    ("(−)-examine", "(-)-examine"),
    ("1,4-examine", "1.4 examine"),
    ("4′-examine", "4'examine"),
    ("2c-x", "2CX"),
])
def test_punctuation_without_meaning_is_ignored(drugs, stored, query):
    drugs({stored: {}})
    assert _slug(query) == stored


# Written by hand. Each pair of rows with different keys is a pair of names
# that must not join.
KEYS = [
    ("2C-B", "2cb"), ("2c b", "2cb"),
    ("(+)-examine", "+examine"), ("(-)-examine", "-examine"),
    ("(−)-examine", "-examine"), ("(±)-examine", "±examine"),
    ("examine", "examine"), ("examine+", "examine+"),
    ("α-zed", "alphazed"), ("alpha-zed", "alphazed"), ("β-zed", "betazed"),
    ("zed", "zed"),
    ("1,4-diol", "1,4diol"), ("1.4 diol", "1,4diol"), ("14-diol", "14diol"),
    ("4′-examine", "4'examine"), ("4-examine", "4examine"),
    ("", ""), ("-", "-"),
]


@pytest.mark.parametrize("name,key", KEYS)
def test_join_key(name, key):
    assert pytripsit.normalize_substance(name) == key


def test_join_keys_of_a_dataset_row_keep_the_sign(drugs):
    drugs({"(+)-examine": {}, "(-)-examine": {}})
    rows = list(dataset.iter_rows("drugs"))
    assert [row["xref"] for row in rows] == [["+examine"], ["-examine"]]
    extra = [pytripsit.drug_to_extra(d)["tripsit_xref"]
             for d in pytripsit.get_all_drugs()]
    assert extra == ["+examine", "-examine"]


def test_the_two_signs_stay_apart(drugs):
    drugs({"(+)-examine": {}, "(-)-examine": {}})
    assert (_slug("(+) examine"), _slug("(-) examine"), _slug("examine")) == (
        "(+)-examine", "(-)-examine", None)


@pytest.mark.parametrize("name,argument", [
    ("02_get_drug.py", "dust"),
    ("07_external_ids.py", "dust"),
    ("08_xref_lookup.py", "du-st"),
])
def test_examples_name_the_candidates(drugs, monkeypatch, capsys, name, argument):
    drugs({"one": {"aliases": ["dust"]}, "two": {"aliases": ["dust"]}})
    monkeypatch.setattr(sys, "argv", [name, argument])
    path = Path(__file__).parent.parent / "examples" / name
    with pytest.raises(SystemExit) as stop:
        runpy.run_path(str(path), run_name="__main__")
    out = capsys.readouterr().out
    assert stop.value.code == 1
    assert "one, two" in out and "no factsheet" not in out


@pytest.mark.parametrize("name", ["beta", "Be-ta"])
def test_slug_wins_over_the_alias_of_another_drug(drugs, name):
    drugs({"alpha": {"aliases": ["beta"]}, "beta": {"name": "beta"}})
    assert _slug(name) == "beta"


def test_exact_punctuation_picks_between_close_names(drugs):
    drugs({"a-bc": {"name": "a-bc"}, "ab-c": {"name": "ab-c"}})
    assert (_slug("a-bc"), _slug("ab-c")) == ("a-bc", "ab-c")
    assert _candidates("abc") == ("a-bc", "ab-c")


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


RACEMATE = ["±-examine", "(±)-examine", "+/-examine", "+/-.examine", "+-examine",
            "(+/-)-examine", "(+-)-examine", "( + / - ) examine", "(+/−)-examine",
            "(-/+)-examine", "-/+examine"]
NOT_RACEMATE = ["(+)-examine", "(-)-examine", "examine"]


@pytest.mark.parametrize("name", RACEMATE)
def test_every_spelling_of_the_racemate_has_one_key(name):
    assert pytripsit.normalize_substance(name) == "±examine"


@pytest.mark.parametrize("query", RACEMATE)
def test_the_racemate_is_never_one_isomer(drugs, query):
    drugs({name: {} for name in NOT_RACEMATE})
    assert _slug(query) is None


@pytest.mark.parametrize("query", RACEMATE)
def test_the_racemate_is_found_by_each_spelling(drugs, query):
    drugs({"(±)-examine": {}, **{name: {} for name in NOT_RACEMATE}})
    assert _slug(query) == "(±)-examine"


@pytest.mark.parametrize("query", ["dl-examine", "d,l-examine", "rac-examine",
                                   "(RS)-examine", "(R,S)-examine"])
def test_other_racemate_prefixes_are_never_one_isomer(drugs, query):
    drugs({name: {} for name in NOT_RACEMATE
           + ["d-examine", "l-examine", "(R)-examine", "(S)-examine"]})
    assert _slug(query) is None


def test_readme_claims_no_shared_key_with_the_siblings():
    readme = (Path(__file__).parent.parent / "README.md").read_text()
    assert "joins on the same" not in readme


UNKNOWN_SIGNS = ["+,-examine", "+|-examine", "+⁄-examine", "+∕-examine", "+\\-examine",
                 "+_-examine", "+~-examine", "∓examine", "(∓)-examine", "+,examine",
                 "-,+examine", "(+,-)-examine", "[+|-]examine", "(+)(-)-examine",
                 "++examine", "--examine", "⊕-examine", "-⁄+examine", "+/-/+examine",
                 "+·-examine", "(+;-)-examine", "~examine"]


@pytest.mark.parametrize("name", UNKNOWN_SIGNS)
def test_an_unknown_sign_group_matches_no_drug(drugs, name):
    drugs({other: {} for other in
           ["(+)-examine", "(-)-examine", "(±)-examine", "examine"]})
    assert _slug(name) is None


@pytest.mark.parametrize("name,slug", [
    ("+examine", "(+)-examine"), ("(+)examine", "(+)-examine"),
    ("[+]-examine", "(+)-examine"), ("-examine", "(-)-examine"),
    ("(−)-examine", "(-)-examine"), ("±examine", "(±)-examine"),
    ("[±]-examine", "(±)-examine"), ("+/-.examine", "(±)-examine"),
])
def test_a_known_sign_form_matches_its_own_drug(drugs, name, slug):
    drugs({other: {} for other in
           ["(+)-examine", "(-)-examine", "(±)-examine", "examine"]})
    assert _slug(name) == slug


def test_a_name_with_an_unknown_sign_group_still_finds_itself(drugs):
    drugs({"+,-examine": {}, "examine": {}})
    assert _slug("+,-examine") == "+,-examine"
    assert _slug("+, -Examine") == "+,-examine"
