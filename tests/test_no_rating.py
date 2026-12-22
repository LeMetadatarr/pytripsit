"""A pair without a rating is never reported as found. All data is invented."""
import json
import re
import runpy
import sys
from pathlib import Path

import pytest
import requests

import pytripsit
from pytripsit import api, dataset, transport
from pytripsit.models import Interaction

EXAMPLES = Path(__file__).parent.parent / "examples"

def _sheet(slug, **fields):
    return {"name": slug, "pretty_name": slug, "properties": {}, **fields}


UNRATED = {
    "empty data list": {"err": None, "data": []},
    "empty item": {"err": None, "data": [{}]},
    "blank rating": {"err": None, "data": [{"status": "  "}]},
    "null rating": {"err": None, "data": [{"result": None}]},
    "item error": {"err": None, "data": [{"err": True, "msg": "invented"}]},
}

UNKNOWN = ["null", "?", "ok", "error", "Unknown", "N/A", "none", "-",
           "Invented new rating", True, 0, {"x": 1}]

BROKEN = {
    "response error": {"err": True, "data": [{"result": "Caution"}]},
    "error only": {"err": True},
    "no data key": {"err": None},
    "data is null": {"err": None, "data": None},
    "data is a mapping": {"err": None, "data": {"status": "Caution"}},
    "item is null": {"err": None, "data": [None]},
    "item is text": {"err": None, "data": ["Caution"]},
    "item reports an error": {"err": None, "data": [{"error": {"code": 500}}]},
}


def _answer(monkeypatch, payload):
    monkeypatch.setattr(transport, "get_interaction_json", lambda a, b: payload)


@pytest.mark.parametrize("payload", UNRATED.values(), ids=UNRATED.keys())
def test_no_rating_is_not_found(monkeypatch, payload):
    _answer(monkeypatch, payload)
    inter = pytripsit.get_interaction("exampline", "2x-test")
    assert (inter.found, inter.status) == (False, "")
    assert inter.as_dict["found"] is False
    assert str(inter) == "exampline + 2x-test: no rating"


# Every label of the repository: docs/reverse-engineering.md and the saved
# samples in tests/fixtures. Severity follows the colours of that table.
LABELS = [
    ("Low Risk & Synergy", 1), ("Low Risk & No Synergy", 1),
    ("Low Risk & Decrease", 1), ("Caution", 2), ("Unsafe", 3),
    ("Dangerous", 4), ("Serotonin Syndrome", 4),
]


@pytest.mark.parametrize("label,severity", LABELS)
@pytest.mark.parametrize("key", ["status", "result"])
def test_every_label_of_the_repository_is_found(monkeypatch, label, severity, key):
    _answer(monkeypatch, {"err": None, "data": [{key: label}]})
    inter = pytripsit.get_interaction("exampline", "2x-test")
    assert (inter.found, inter.status, inter.conflict) == (True, label, [])
    assert str(inter) == f"exampline + 2x-test: {label}"
    assert pytripsit.models.RATINGS[label] == severity


def test_table_holds_every_label_of_the_docs_and_fixtures():
    root = Path(__file__).parent
    doc = (root.parent / "docs" / "reverse-engineering.md").read_text()
    table = doc.split("Status vocabulary")[1].split("\n###")[0]
    labels = set(re.findall(r"^\| `([^`]+)` \|", table, re.M))
    for fixture in (root / "fixtures").glob("*.json"):
        labels |= set(re.findall(r'"(?:status|result)": "([^"]+)"', fixture.read_text()))
    assert labels == {label for label, _ in LABELS}


@pytest.mark.parametrize("status,result,expected", [
    ("Dangerous", "Low Risk & Synergy", "Dangerous"),
    ("Low Risk & Synergy", "Dangerous", "Dangerous"),
    ("Low Risk & No Synergy", "Unsafe", "Unsafe"),
    ("Caution", "Serotonin Syndrome", "Serotonin Syndrome"),
    ("unknown", "Dangerous", "Dangerous"),
])
def test_the_most_severe_of_two_ratings_wins(monkeypatch, status, result, expected):
    _answer(monkeypatch, {"err": None, "data": [{"status": status, "result": result}]})
    inter = pytripsit.get_interaction("exampline", "2x-test")
    assert (inter.found, inter.status) == (True, expected)
    assert inter.conflict == [status, result]
    assert str(inter).endswith(f"(conflicting ratings: {status}, {result})")


@pytest.mark.parametrize("status,result", [
    ("Low Risk & Synergy", "Invented new rating"),
    ("Invented new rating", "Caution"),
])
def test_an_unknown_text_beside_a_milder_label_wins(monkeypatch, status, result):
    _answer(monkeypatch, {"err": None, "data": [{"status": status, "result": result}]})
    inter = pytripsit.get_interaction("exampline", "2x-test")
    assert (inter.found, inter.status) == (False, "unknown rating")
    assert (inter.unknown_rating, inter.conflict) == (
        "Invented new rating", [status, result])


@pytest.mark.parametrize("raw", UNKNOWN, ids=str)
def test_unknown_rating_is_not_found_and_keeps_the_text(monkeypatch, raw):
    _answer(monkeypatch, {"err": None, "data": [{"status": raw}]})
    inter = pytripsit.get_interaction("exampline", "2x-test")
    assert (inter.found, inter.status, inter.unknown_rating) == (
        False, "unknown rating", str(raw))
    assert str(inter) == f"exampline + 2x-test: unknown rating {str(raw)!r}"
    assert inter.as_dict["unknown_rating"] == str(raw)


def test_hand_built_unknown_rating_is_not_found():
    inter = Interaction("a", "b", status="ok")
    assert (inter.found, inter.status, inter.unknown_rating) == (
        False, "unknown rating", "ok")


@pytest.mark.parametrize("payload", BROKEN.values(), ids=BROKEN.keys())
def test_broken_answer_raises(monkeypatch, payload):
    _answer(monkeypatch, payload)
    with pytest.raises(pytripsit.TripSitError):
        pytripsit.get_interaction("exampline", "2x-test")


@pytest.mark.parametrize("payload", BROKEN.values(), ids=BROKEN.keys())
def test_broken_answer_keeps_the_earlier_combos_file(monkeypatch, tmp_path, payload):
    _answer(monkeypatch, payload)
    out = tmp_path / "combos.jsonl"
    out.write_text("earlier export\n")
    with pytest.raises(pytripsit.TripSitError):
        dataset.export_jsonl("combos", str(out), exemplars={"x": "exampline"})
    assert [(p.name, p.read_text()) for p in tmp_path.iterdir()] == [
        ("combos.jsonl", "earlier export\n")]


def test_export_all_replaces_nothing_unless_all_configs_finish(monkeypatch, tmp_path):
    monkeypatch.setattr(transport, "get_json",
                        lambda path: {"err": None, "data": [{"e": _sheet("e")}]})
    monkeypatch.setattr(api, "_drug_cache", None)
    _answer(monkeypatch, {"err": True})
    for name in ("drugs.jsonl", "combos.jsonl"):
        (tmp_path / name).write_text("earlier export\n")
    with pytest.raises(pytripsit.TripSitError):
        dataset.export_all(str(tmp_path), verbose=False)
    assert sorted((p.name, p.read_text()) for p in tmp_path.iterdir()) == [
        ("combos.jsonl", "earlier export\n"), ("drugs.jsonl", "earlier export\n")]


def test_note_is_kept_without_a_rating(monkeypatch):
    _answer(monkeypatch, {"err": None, "data": [{"note": "Invented note."}]})
    inter = pytripsit.get_interaction("exampline", "2x-test")
    assert (inter.found, inter.note) == (False, "Invented note.")


def test_hand_built_interaction_without_rating_is_not_found():
    assert Interaction("a", "b").found is False


def test_combo_row_keeps_an_unknown_rating(monkeypatch, tmp_path):
    _answer(monkeypatch, {"err": None, "data": [{"status": "ok"}]})
    out = tmp_path / "combos.jsonl"
    dataset.export_jsonl("combos", str(out), exemplars={"x": "exampline"})
    row = json.loads(out.read_text())
    assert (row["found"], row["status"], row["unknown_rating"]) == (
        False, "unknown rating", "ok")


def test_combo_rows_and_jsonl_mark_no_rating(monkeypatch, tmp_path):
    _answer(monkeypatch, {"err": None, "data": []})
    out = tmp_path / "combos.jsonl"
    dataset.export_jsonl("combos", str(out), exemplars={"x": "exampline"})
    row = json.loads(out.read_text())
    assert (row["found"], row["status"]) == (False, "")


@pytest.mark.parametrize("name,expected", [
    ("03_get_interaction.py",
     "exampline + 2x-test: no rating\n"
     "No rating is known. This does not say that the pair is safe.\n"),
    ("04_category_matrix.py", "-> no rating"),
    ("11_combo_matrix_grid.py", "no rating"),
])
def test_examples_say_no_rating(monkeypatch, capsys, name, expected):
    _answer(monkeypatch, {"err": None, "data": []})
    monkeypatch.setattr(pytripsit, "set_delay", lambda seconds: None)
    monkeypatch.setattr(sys, "argv", [name, "exampline", "2x-test"])
    try:
        runpy.run_path(str(EXAMPLES / name), run_name="__main__")
    except SystemExit as stop:
        assert stop.code == 1
    out = capsys.readouterr().out
    if name.startswith("03"):
        assert out == expected
    else:
        rows = [line for line in out.splitlines() if " x " in line][1 if name.startswith("11") else 0:]
        assert rows and all(line.endswith(expected) for line in rows)


FAILED_LOADS = {
    "response error": {"err": True, "data": [{"exampline": _sheet("exampline")}]},
    "empty data": {"err": None, "data": []},
    "empty mapping": {"err": None, "data": [{}]},
    "no data": {"err": None},
    "data is text": {"err": None, "data": "Invented"},
    "factsheet is null": {"err": None, "data": [{"exampline": None}]},
    "factsheet is text": {"err": None, "data": [{"msg": "invented"}]},
    "factsheet is empty": {"err": None, "data": [{"exampline": {}}]},
    "an error object": {"err": None, "data": [{"error": {"code": 500}}]},
    "one bad entry": {"err": None, "data": [{"e": _sheet("e"), "error": {"code": 500}}]},

}


@pytest.mark.parametrize("payload", FAILED_LOADS.values(), ids=FAILED_LOADS.keys())
def test_failed_factsheet_load_raises_and_is_not_cached(monkeypatch, payload):
    answers = [payload, {"err": None, "data": [{"exampline": _sheet("exampline")}]}]
    monkeypatch.setattr(transport, "get_json", lambda path: answers.pop(0))
    monkeypatch.setattr(api, "_drug_cache", None)
    monkeypatch.setattr(api, "_alias_index", None)
    with pytest.raises(pytripsit.TripSitError):
        pytripsit.get_drug("exampline")
    assert pytripsit.get_drug("exampline").slug == "exampline"


def test_session_never_serves_an_archived_copy(monkeypatch):
    monkeypatch.setenv("UNBLOCK_REQUESTS_WAYBACK_FALLBACK", "1")
    monkeypatch.setattr(transport, "_session", None)
    monkeypatch.setattr(transport, "_force_requests", False)
    assert transport.get_session().wayback_fallback is False


class _Session:
    """Answers each request with the next (status code, body) pair."""

    def __init__(self, *answers):
        self.answers = list(answers)

    def get(self, url, **kwargs):
        resp = requests.Response()
        resp.status_code, body = self.answers.pop(0)
        resp._content = json.dumps(body).encode()
        return resp


@pytest.fixture
def server(monkeypatch):
    def install(*answers):
        monkeypatch.setattr(transport, "_session", _Session(*answers))
    monkeypatch.setattr(transport, "_min_delay", 0.0)
    monkeypatch.setattr(api, "_drug_cache", None)
    monkeypatch.setattr(api, "_alias_index", None)
    return install


def test_http_500_raises_and_the_next_call_finds_the_drug(server):
    server((500, {}), (200, {"err": None, "data": [{"exampline": _sheet("exampline")}]}))
    with pytest.raises(requests.HTTPError):
        pytripsit.get_drug("exampline")
    assert pytripsit.get_drug("exampline").slug == "exampline"


def test_http_500_on_a_pair_raises_and_is_not_kept(server):
    server((500, {}), (200, {"err": None, "data": [{"result": "Caution"}]}))
    with pytest.raises(requests.HTTPError):
        pytripsit.get_interaction("exampline", "2x-test")
    assert pytripsit.get_interaction("exampline", "2x-test").status == "Caution"


@pytest.mark.parametrize("config", ["drugs", "combos"])
def test_failed_export_keeps_the_earlier_file(server, tmp_path, config):
    server((500, {}))
    out = tmp_path / f"{config}.jsonl"
    out.write_text("earlier export\n")
    with pytest.raises(requests.HTTPError):
        dataset.export_jsonl(config, str(out), exemplars={"x": "exampline"})
    assert out.read_text() == "earlier export\n"


def test_wayback_transport_is_refused(monkeypatch):
    from unblock_requests import CloudflareSession

    archived = []
    monkeypatch.setattr(CloudflareSession, "_via_wayback",
                        lambda self, url, proxies=None: archived.append(url))
    monkeypatch.setenv("UNBLOCK_REQUESTS_TRANSPORT", " WayBack ")
    monkeypatch.setattr(transport, "_session", None)
    monkeypatch.setattr(transport, "_force_requests", False)
    monkeypatch.setattr(transport, "_min_delay", 0.0)
    with pytest.raises(pytripsit.TripSitError, match="archive.*old rating can be wrong"):
        pytripsit.get_interaction("exampline", "2x-test")
    assert archived == []


def test_one_sparse_entry_does_not_block_the_lookups(monkeypatch):
    mapping = {
        "bare": {"name": "bare"},
        "odd": {"pretty_name": "Odd", "aliases": "xy", "categories": None,
                "properties": "text", "formatted_dose": "text"},
        "e": _sheet("e"),
    }
    monkeypatch.setattr(transport, "get_json",
                        lambda path: {"err": None, "data": [mapping]})
    monkeypatch.setattr(api, "_drug_cache", None)
    monkeypatch.setattr(api, "_alias_index", None)
    assert [pytripsit.get_drug(n).slug for n in ("bare", "odd", "e")] == ["bare", "odd", "e"]
    assert pytripsit.get_drug("x") is None
    assert pytripsit.get_drug("odd").aliases == []


def test_two_exports_at_once_each_write_a_whole_file(monkeypatch, tmp_path):
    out = str(tmp_path / "drugs.jsonl")
    counts = []

    def rows(config, limit=None, exemplars=None):
        if not counts:
            counts.append(None)
            yield {"run": 1, "row": 1}
            counts[0] = dataset.export_jsonl("drugs", out)
            yield {"run": 1, "row": 2}
        else:
            for row in (1, 2, 3):
                yield {"run": 2, "row": row}

    monkeypatch.setattr(dataset, "iter_rows", rows)
    first = dataset.export_jsonl("drugs", out)
    assert (first, counts) == (2, [3])
    assert [json.loads(line) for line in open(out)] == [
        {"run": 1, "row": 1}, {"run": 1, "row": 2}]
    assert [p.name for p in tmp_path.iterdir()] == ["drugs.jsonl"]


def test_plain_pytest_sends_nothing_to_tripsit(pytestconfig):
    assert "-m 'not live'" in pytestconfig.getini("addopts") or \
        pytestconfig.getini("addopts") == ["-m", "not live"]
