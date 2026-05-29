"""List every category in the corpus with how many factsheets carry it.

    python examples/06_categories.py
"""
from collections import Counter

import pytripsit

counts = Counter()
for drug in pytripsit.get_all_drugs():
    counts.update(drug.categories)

for category in pytripsit.categories():
    print(f"  {category:<20} {counts[category]:>4}")
