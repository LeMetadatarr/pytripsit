"""Convert a drug into a flat `tripsit_*` extra dict.

    python examples/07_external_ids.py ketamine
"""
import json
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

extra = pytripsit.drug_to_extra(drug)
print(json.dumps(extra, indent=2, ensure_ascii=False))
