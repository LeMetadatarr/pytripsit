"""Cross-reference: find a TripSit factsheet by a normalised substance name.

The normalised join key (lower-case, no punctuation) is the value that bridges
TripSit onto the sibling corpora (pyerowid / pypsychonaut).

    python examples/08_xref_lookup.py 2C-B
"""
import sys

import pytripsit

name = sys.argv[1] if len(sys.argv) > 1 else "2C-B"
target = pytripsit.normalize_substance(name)
print(f"join key for {name!r}: {target}")

hits = [d for d in pytripsit.get_all_drugs() if target in pytripsit.xref_keys(d)]
if len(hits) > 1:
    # The join key drops signs, so it cannot choose between these.
    print("more than one factsheet has that join key:",
          ", ".join(d.slug for d in hits))
    raise SystemExit(1)
if not hits:
    print("no factsheet matches that join key")
    raise SystemExit(1)

hit = hits[0]
print(f"  -> {hit.name} ({hit.slug})")
print(f"     url:  {pytripsit.factsheet_url(hit.slug)}")
print(f"     xref: {', '.join(pytripsit.xref_keys(hit))}")
