"""pytripsit — Python client for the TripSit open drug/interaction JSON API.

TripSit (https://tripsit.me) publishes harm-reduction drug factsheets and a
drug-combination chart through an open, key-less JSON API. This client wraps
``getAllDrugs`` and ``getInteraction`` into typed dataclasses, derives the
category combo matrix, and exports HF-ready datasets.
"""
from __future__ import annotations

from pytripsit.version import __version__
from pytripsit import transport
from pytripsit.transport import set_delay, reset_session, get_json, use_requests
from pytripsit.models import Drug, Interaction, TripSitError
from pytripsit.api import (
    get_all_drugs,
    get_all_drugs_map,
    get_drug,
    AmbiguousDrugName,
    get_interaction,
    categories,
    category_matrix,
    CATEGORY_EXEMPLARS,
)
from pytripsit.ids import (
    drug_to_extra,
    id_from_url,
    factsheet_url,
    normalize_substance,
    xref_keys,
)

__all__ = [
    "__version__",
    # transport
    "transport",
    "set_delay",
    "reset_session",
    "get_json",
    "use_requests",
    # models
    "Drug",
    "Interaction",
    "TripSitError",
    # api
    "get_all_drugs",
    "get_all_drugs_map",
    "get_drug",
    "AmbiguousDrugName",
    "get_interaction",
    "categories",
    "category_matrix",
    "CATEGORY_EXEMPLARS",
    # ids / cross-ref
    "drug_to_extra",
    "id_from_url",
    "factsheet_url",
    "normalize_substance",
    "xref_keys",
]
