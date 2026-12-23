"""Offline (fixture-backed) tests for pytripsit + one live smoke."""
import json
import os

import pytest

import pytripsit
from pytripsit import api, dataset, ids
from pytripsit._clean import dedupe, format_times, slugify
from pytripsit.models import Drug, Interaction


# ---------------------------------------------------------------------------
# _clean helpers (pure, no fixtures)
# ---------------------------------------------------------------------------

class TestClean:
    def test_slugify(self):
        assert slugify("2C-B") == "2c-b" or slugify("2C-B") == "2cb"

    def test_dedupe_case_insensitive(self):
        assert dedupe(["Acid", "acid", "", "LSD"]) == ["Acid", "LSD"]

    def test_format_times(self):
        assert format_times({"_unit": "hours", "value": "9-14"}) == ("9-14 hours", {})
        assert format_times(None) == ("", {})


# ---------------------------------------------------------------------------
# Drug parsing & lookup
# ---------------------------------------------------------------------------

class TestDrugs:
    def test_get_all_drugs(self, offline):
        drugs = pytripsit.get_all_drugs()
        assert len(drugs) == 6
        assert all(isinstance(d, Drug) for d in drugs)

    def test_get_drug_by_slug(self, offline):
        lsd = pytripsit.get_drug("lsd")
        assert lsd is not None
        assert lsd.pretty_name == "LSD"
        assert "psychedelic" in lsd.categories

    def test_get_drug_by_alias(self, offline):
        lsd = pytripsit.get_drug("acid")
        assert lsd is not None and lsd.slug == "lsd"

    def test_get_drug_case_punct_insensitive(self, offline):
        a = pytripsit.get_drug("2C-B")
        b = pytripsit.get_drug("2cb")
        assert a is not None and a is b

    def test_get_drug_missing(self, offline):
        assert pytripsit.get_drug("definitely-not-a-drug") is None

    def test_dose_per_roa(self, offline):
        lsd = pytripsit.get_drug("lsd")
        assert "Oral" in lsd.dose
        assert lsd.dose["Oral"]["Common"]

    def test_durations(self, offline):
        lsd = pytripsit.get_drug("lsd")
        assert "hours" in lsd.duration
        assert lsd.onset

    def test_as_dict_roundtrips_keys(self, offline):
        lsd = pytripsit.get_drug("lsd")
        d = lsd.as_dict
        for k in ("slug", "pretty_name", "categories", "dose", "duration"):
            assert k in d

    def test_categories(self, offline):
        cats = pytripsit.categories()
        assert "psychedelic" in cats and "stimulant" in cats


# ---------------------------------------------------------------------------
# Interactions
# ---------------------------------------------------------------------------

class TestInteraction:
    def test_get_interaction(self, offline):
        inter = pytripsit.get_interaction("LSD", "MDMA")
        assert isinstance(inter, Interaction)
        assert inter.found
        assert inter.status  # e.g. "Low Risk & Synergy"
        assert inter.color

    def test_interaction_not_found(self):
        inter = Interaction.from_api("x", "y", {"err": True, "msg": "x not found"})
        assert not inter.found
        assert inter.status == ""

    def test_category_matrix(self, offline):
        matrix = pytripsit.category_matrix(
            exemplars={"psychedelic": "lsd", "stimulant": "mdma"})
        # 2 categories, include_self -> (a,a),(a,b),(b,b) = 3 pairs
        assert len(matrix) == 3
        assert {(m.category_a, m.category_b) for m in matrix} == {
            ("psychedelic", "psychedelic"),
            ("psychedelic", "stimulant"),
            ("stimulant", "stimulant"),
        }


# ---------------------------------------------------------------------------
# ids / cross-reference
# ---------------------------------------------------------------------------

class TestIds:
    def test_drug_to_extra(self, offline):
        lsd = pytripsit.get_drug("lsd")
        extra = ids.drug_to_extra(lsd)
        assert extra["tripsit_slug"] == "lsd"
        assert "tripsit_categories" in extra
        assert "tripsit_xref" in extra
        assert extra["tripsit_url"].endswith("/lsd")

    def test_normalize_substance(self):
        assert ids.normalize_substance("2C-B") == "2cb"
        assert ids.normalize_substance("2c b") == "2cb"

    def test_xref_keys(self, offline):
        lsd = pytripsit.get_drug("lsd")
        keys = ids.xref_keys(lsd)
        assert "lsd" in keys and "acid" in keys

    def test_id_from_url(self):
        assert ids.id_from_url("https://drugs.tripsit.me/factsheet/mdma") == "mdma"
        assert ids.id_from_url("https://x/combo?drug=lsd") == "lsd"
        assert ids.id_from_url("https://example.com/") is None


# ---------------------------------------------------------------------------
# dataset
# ---------------------------------------------------------------------------

class TestDataset:
    def test_drugs_rows(self, offline):
        rows = list(dataset.iter_rows("drugs"))
        assert len(rows) == 6
        r = rows[0]
        for k in ("slug", "categories", "dose", "duration", "xref"):
            assert k in r

    def test_combos_rows(self, offline):
        rows = list(dataset.iter_rows(
            "combos", exemplars={"psychedelic": "lsd", "stimulant": "mdma"}))
        assert len(rows) == 3
        assert rows[0]["category_a"] and "status" in rows[0]

    def test_export_jsonl(self, offline, tmp_path):
        p = tmp_path / "drugs.jsonl"
        n = dataset.export_jsonl("drugs", str(p), limit=3)
        assert n == 3
        lines = p.read_text().strip().splitlines()
        assert len(lines) == 3
        assert json.loads(lines[0])["slug"]

    def test_unknown_config(self, offline):
        with pytest.raises(ValueError):
            list(dataset.iter_rows("nope"))


# ---------------------------------------------------------------------------
# Live smoke (deselected by default: pytest -m "not live")
# ---------------------------------------------------------------------------

@pytest.mark.live
class TestLive:
    def test_live_all_drugs_and_interaction(self):
        drugs = pytripsit.get_all_drugs(refresh=True)
        assert len(drugs) > 500
        inter = pytripsit.get_interaction("LSD", "MDMA")
        assert inter.found and inter.status
