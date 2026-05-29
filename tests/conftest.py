"""Shared pytest fixtures for pytripsit.

Offline tests stub :mod:`pytripsit.transport` with saved JSON fixtures so the
suite never touches the network. The one ``-m live`` test hits the real API.
"""
import json
import os

import pytest

import pytripsit
from pytripsit import api, transport

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def _load(name):
    with open(os.path.join(FIXTURES, name), encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture
def all_drugs_payload():
    return _load("getAllDrugs.json")


@pytest.fixture
def interaction_payload():
    return _load("getInteraction_LSD_MDMA.json")


@pytest.fixture
def offline(monkeypatch, all_drugs_payload, interaction_payload):
    """Route transport calls to the saved fixtures and clear the drug cache."""
    def fake_get_json(path):
        if path == "getAllDrugs":
            return all_drugs_payload
        raise AssertionError(f"unexpected offline get_json({path!r})")

    def fake_interaction(a, b):
        return interaction_payload

    monkeypatch.setattr(transport, "get_json", fake_get_json)
    monkeypatch.setattr(transport, "get_interaction_json", fake_interaction)
    monkeypatch.setattr(api.transport, "get_json", fake_get_json)
    monkeypatch.setattr(api.transport, "get_interaction_json", fake_interaction)
    monkeypatch.setattr(api, "_drug_cache", None)
    monkeypatch.setattr(api, "_alias_index", None)
    yield
