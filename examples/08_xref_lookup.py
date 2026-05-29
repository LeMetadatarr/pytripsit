"""Cross-reference: find a TripSit factsheet by a normalised substance name.

The normalised join key (lower-case, no punctuation) is the value that bridges
TripSit onto the sibling corpora (pyerowid / pypsychonaut / metadatarr).

    python examples/08_xref_lookup.py 2C-B
"""
import sys

import pytripsit

name = sys.argv[1] if len(sys.argv) > 1 else "2C-B"
target = pytripsit.normalize_substance(name)
print(f"join key for {name!r}: {target}")

hit = next(
    (d for d in pytripsit.get_all_drugs() if target in pytripsit.xref_keys(d)),
    None,
)
if hit is None:
    print("no factsheet matches that join key")
    raise SystemExit(1)

print(f"  -> {hit.name} ({hit.slug})")
print(f"     url:  {pytripsit.factsheet_url(hit.slug)}")
print(f"     xref: {', '.join(pytripsit.xref_keys(hit))}")
