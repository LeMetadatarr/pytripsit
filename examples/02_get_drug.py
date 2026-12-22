"""Look up one drug by slug, name, or alias and print its factsheet.

    python examples/02_get_drug.py acid
"""
import sys

import pytripsit

query = sys.argv[1] if len(sys.argv) > 1 else "lsd"

try:
    drug = pytripsit.get_drug(query)
except pytripsit.AmbiguousDrugName as error:
    print(error)
    raise SystemExit(1)
if drug is None:
    print(f"no factsheet matches {query!r}")
    raise SystemExit(1)

print(drug.name)
print("  slug:       ", drug.slug)
print("  aliases:    ", ", ".join(drug.aliases) or "-")
print("  categories: ", ", ".join(drug.categories) or "-")
print("  onset:      ", drug.onset or "-")
print("  duration:   ", drug.duration or "-")
print("  summary:    ", drug.summary or "-")
for roa, tiers in drug.dose.items():
    print(f"  dose [{roa}]:")
    for tier, value in tiers.items():
        print(f"      {tier:<10} {value}")
