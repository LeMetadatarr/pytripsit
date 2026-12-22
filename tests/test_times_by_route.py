"""Times that TripSit gives for each route keep their route and value."""
import pytest

import pytripsit
from pytripsit import dataset, ids
from pytripsit.models import Drug


def test_a_duration_for_each_route_is_kept(offline):
    d = pytripsit.get_drug("2c-b")
    assert d.duration_by_roa == {"Insufflated": "2-4 hours", "Oral": "4-8 hours", "Rectal": "3-5 hours"}
    assert d.duration == "Insufflated: 2-4 hours; Oral: 4-8 hours; Rectal: 3-5 hours"
    assert d.onset_by_roa == {"Insufflated": "1-10 minutes", "Oral": "20-75 minutes", "Rectal": "5-20 minutes"}


def test_an_onset_for_each_route_is_kept(offline):
    d = pytripsit.get_drug("ketamine")
    assert d.onset == ("Insufflated: 7.5-20 minutes; Intramuscular: 2-7.5 minutes; "
                       "Intravenous: 0-2 minutes; Oral: 10-75 minutes")
    assert d.duration == "1-2 hours" and d.duration_by_roa == {}


def test_no_saved_route_value_is_lost(offline, all_drugs_payload):
    raw = all_drugs_payload["data"][0]
    drugs = {d.slug: d for d in pytripsit.get_all_drugs()}
    for slug, sheet in raw.items():
        for source, field in (("formatted_duration", "duration"), ("formatted_onset", "onset"),
                              ("formatted_aftereffects", "after_effects")):
            text = getattr(drugs[slug], field)
            for key, value in (sheet.get(source) or {}).items():
                if key != "_unit":
                    assert value in text, (slug, field, key)
        for roa, tiers in (sheet.get("formatted_dose") or {}).items():
            assert drugs[slug].dose[roa] == tiers


def test_exports_carry_the_routes(offline):
    row = next(r for r in dataset.iter_rows("drugs") if r["slug"] == "2c-b")
    assert row["duration_by_roa"]["Oral"] == "4-8 hours"
    assert "Oral: 20-75 minutes" in row["onset"] and row["after_effects_by_roa"] == {}
    assert "Oral: 4-8 hours" in ids.drug_to_extra(pytripsit.get_drug("2c-b"))["tripsit_duration"]


@pytest.mark.parametrize("blob, text", [
    (None, ""),
    ({"_unit": "hours"}, ""),
    ({"_unit": "hours", "value": ""}, ""),
    ({"_unit": "hours", "value": "hours"}, ""),
    ({"_unit": "hours", "Oral": ""}, ""),
    ({"_unit": "hours", "Oral": {}}, ""),
    ("minutes", ""),
    ({"value": "9-14"}, "9-14"),
    ({"_unit": "hours", "value": 6}, "6 hours"),
    ({"_unit": "hours", "value": 0}, "0 hours"),
    ({"_unit": "hours", "value": "varies"}, "varies"),
    ({"_unit": "hours", "value": "1-2", "Oral": "3"}, "1-2 hours; Oral: 3 hours"),
    ("2-4 hours", "2-4 hours"),
    ({"_unit": "hours", "Oral": {"min": "2", "max": "4"}}, '{"_unit": "hours", "Oral": {"min": "2", "max": "4"}}'),
    (["2", "4"], '["2", "4"]'),
])
def test_each_shape_of_a_time(blob, text):
    assert Drug.from_api("x", {"formatted_duration": blob}).duration == text


def test_a_dose_of_an_unknown_shape_is_not_dropped():
    d = Drug.from_api("x", {"formatted_dose": {"Oral": "10mg", "Rectal": {"Common": ["1", "2"], "Light": 0}}})
    assert d.dose == {"Oral": {"raw": "10mg"}, "Rectal": {"Common": '["1", "2"]', "Light": "0"}}
    assert Drug.from_api("x", {"formatted_dose": "10mg"}).properties["formatted_dose"] == "10mg"


@pytest.mark.parametrize("value", ["30-60 minutes", "90 seconds", "2 hrs", "30min", "1-2h", "1 Day", "5 mins"])
@pytest.mark.parametrize("source, field", [("formatted_duration", "duration"), ("formatted_onset", "onset"),
                                           ("formatted_aftereffects", "after_effects")])
def test_a_value_with_its_own_unit_gets_no_second_unit(source, field, value):
    d = Drug.from_api("x", {source: {"_unit": "hours", "value": value, "Oral": value, "Rectal": "2-3"}})
    assert getattr(d, field) == f"{value}; Oral: {value}; Rectal: 2-3 hours"
    assert getattr(d, f"{field}_by_roa") == {"Oral": value, "Rectal": "2-3 hours"}
