"""Fetch the TripSit interaction between two drugs.

    python examples/03_get_interaction.py lsd mdma
"""
import sys

import pytripsit

a = sys.argv[1] if len(sys.argv) > 1 else "lsd"
b = sys.argv[2] if len(sys.argv) > 2 else "mdma"

inter = pytripsit.get_interaction(a, b)
print(inter)                       # "<a> + <b>: <status>" or "no rating"
if inter.definition:
    print("  definition:", inter.definition)
if inter.note:
    print("  note:      ", inter.note)
if not inter.found:
    print("No rating is known. This does not say that the pair is safe.")
    raise SystemExit(1)
