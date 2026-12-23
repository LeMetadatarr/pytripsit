"""Fetch every TripSit factsheet and print a quick summary.

    python examples/01_get_all_drugs.py
"""
import pytripsit

drugs = pytripsit.get_all_drugs()
print(f"{len(drugs)} factsheets")

for drug in drugs[:10]:
    cats = ", ".join(drug.categories) or "-"
    print(f"  {drug.slug:<20} {drug.name:<24} [{cats}]")
