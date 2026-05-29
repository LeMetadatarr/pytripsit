"""Recover a TripSit slug from a factsheet/combo URL, then fetch the drug.

    python examples/10_id_from_url.py https://drugs.tripsit.me/factsheet/lsd
"""
import sys

import pytripsit

url = sys.argv[1] if len(sys.argv) > 1 else "https://drugs.tripsit.me/factsheet/lsd"

slug = pytripsit.id_from_url(url)
print(f"slug: {slug}")
if not slug:
    print("no slug found in that URL")
    raise SystemExit(1)

drug = pytripsit.get_drug(slug)
if drug is not None:
    print(f"  -> {drug.name} [{', '.join(drug.categories) or '-'}]")
