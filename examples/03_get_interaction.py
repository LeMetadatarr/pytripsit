"""Fetch the TripSit interaction between two drugs.

    python examples/03_get_interaction.py lsd mdma
"""
import sys

import pytripsit

a = sys.argv[1] if len(sys.argv) > 1 else "lsd"
b = sys.argv[2] if len(sys.argv) > 2 else "mdma"

inter = pytripsit.get_interaction(a, b)
if not inter.found:
    print(f"TripSit could not resolve {a!r} + {b!r}")
    raise SystemExit(1)

print(inter)                       # "<a> + <b>: <status>"
print("  status:    ", inter.status or "-")
print("  definition:", inter.definition or "-")
print("  note:      ", inter.note or "-")
