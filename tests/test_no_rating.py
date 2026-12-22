"""A pair without a rating is never reported as found. All data is invented."""
import json
import runpy
import sys
from pathlib import Path

import pytest
import requests

import pytripsit
from pytripsit import api, dataset, transport
from pytripsit.models import Interaction

EXAMPLES = Path(__file__).parent.parent / "examples"

UNRATED = {
    "empty data list": {"err": None, "data": []},
    "no data key": {"err": None},
    "data is null": {"err": None, "data": None},
    "data is a mapping": {"err": None, "data": {"status": "Invented"}},
    "item is null": {"err": None, "data": [None]},
    "item is text": {"err": None, "data": ["Invented"]},
    "empty item": {"err": None, "data": [{}]},
    "blank rating": {"err": None, "data": [{"status": "  "}]},
    "null rating": {"err": None, "data": [{"result": None}]},
    "unknown": {"err": None, "data": [{"result": "Unknown"}]},
    "n/a": {"err": None, "data": [{"status": "N/A"}]},
    "none": {"err": None, "data": [{"status": "none"}]},
    "dash": {"err": None, "data": [{"status": "-"}]},
    "rating is a boolean": {"err": None, "data": [{"status": True}]},
    "rating is a mapping": {"err": None, "data": [{"status": {"x": 1}}]},
    "item error": {"err": None, "data": [{"err": True, "msg": "invented"}]},
    "response error": {"err": True, "data": [{"result": "Invented rating"}]},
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


@pytest.mark.parametrize("item,status", [
    ({"result": "Invented new rating"}, "Invented new rating"),
    ({"status": "unknown", "result": "Invented rating"}, "Invented rating"),
    ({"status": "Invented rating"}, "Invented rating"),
])
def test_rating_is_passed_on_as_sent(monkeypatch, item, status):
    _answer(monkeypatch, {"err": None, "data": [item]})
    inter = pytripsit.get_interaction("exampline", "2x-test")
    assert (inter.found, inter.status) == (True, status)
    assert str(inter) == f"exampline + 2x-test: {status}"


def test_note_is_kept_without_a_rating(monkeypatch):
    _answer(monkeypatch, {"err": None, "data": [{"note": "Invented note."}]})
    inter = pytripsit.get_interaction("exampline", "2x-test")
    assert (inter.found, inter.note) == (False, "Invented note.")


def test_hand_built_interaction_without_rating_is_not_found():
    assert Interaction("a", "b").found is False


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
    "response error": {"err": True, "data": [{"exampline": {"name": "exampline"}}]},
    "empty data": {"err": None, "data": []},
    "empty mapping": {"err": None, "data": [{}]},
    "no data": {"err": None},
    "data is text": {"err": None, "data": "Invented"},
    "factsheet is null": {"err": None, "data": [{"exampline": None}]},
    "factsheet is text": {"err": None, "data": [{"msg": "invented"}]},
    "factsheet is empty": {"err": None, "data": [{"exampline": {}}]},
}


@pytest.mark.parametrize("payload", FAILED_LOADS.values(), ids=FAILED_LOADS.keys())
def test_failed_factsheet_load_raises_and_is_not_cached(monkeypatch, payload):
    answers = [payload, {"err": None, "data": [{"exampline": {"name": "exampline"}}]}]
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
    server((500, {}), (200, {"err": None, "data": [{"exampline": {"name": "exampline"}}]}))
    with pytest.raises(requests.HTTPError):
        pytripsit.get_drug("exampline")
    assert pytripsit.get_drug("exampline").slug == "exampline"


def test_http_500_on_a_pair_raises_and_is_not_kept(server):
    server((500, {}), (200, {"err": None, "data": [{"result": "Invented rating"}]}))
    with pytest.raises(requests.HTTPError):
        pytripsit.get_interaction("exampline", "2x-test")
    assert pytripsit.get_interaction("exampline", "2x-test").status == "Invented rating"


@pytest.mark.parametrize("config", ["drugs", "combos"])
def test_failed_export_keeps_the_earlier_file(server, tmp_path, config):
    server((500, {}))
    out = tmp_path / f"{config}.jsonl"
    out.write_text("earlier export\n")
    with pytest.raises(requests.HTTPError):
        dataset.export_jsonl(config, str(out), exemplars={"x": "exampline"})
    assert out.read_text() == "earlier export\n"
