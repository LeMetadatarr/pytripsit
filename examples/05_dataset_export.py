"""Export the drugs dataset config to a JSONL file.

    python examples/05_dataset_export.py            # full drugs.jsonl
    python examples/05_dataset_export.py 10         # first 10 rows only
"""
import sys

from pytripsit import dataset

limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
out = "drugs.jsonl"

n = dataset.export_jsonl("drugs", out, limit=limit, verbose=True)
print(f"wrote {n} rows -> {out}")
