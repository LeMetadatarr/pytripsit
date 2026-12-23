"""Export every dataset config into a directory.

The combos config issues O(n^2/2) live requests, so the delay is bumped up.

    python examples/09_dataset_export_all.py [out_dir]
"""
import sys

import pytripsit
from pytripsit import dataset

out_dir = sys.argv[1] if len(sys.argv) > 1 else "tripsit_dataset"

pytripsit.set_delay(3.0)
counts = dataset.export_all(out_dir, verbose=True)
print("done:", counts)
