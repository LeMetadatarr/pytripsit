"""HF-publishable dataset builders for TripSit.

Two configs, each a stream of flat JSON rows:

- **drugs** — one row per factsheet (slug, aliases, categories, dose-per-RoA,
  duration, onset, after_effects, summary, properties).
- **combos** — the derived category-by-category interaction matrix (one row per
  category pair: drug/category A & B, status, definition, note).

Rows are emitted lazily so a caller can ``export_jsonl`` straight to disk
without holding the corpus in memory. See ``docs/dataset.md`` and
``PROVENANCE.md`` — the data is © TripSit, redistributed for harm reduction.

Run::

    python -m pytripsit.dataset drugs --out drugs.jsonl --limit 10
    python -m pytripsit.dataset combos --out combos.jsonl
"""
from __future__ import annotations

import argparse
import json
from itertools import chain, islice
from typing import Dict, Iterator, List, Optional

from pytripsit import api
from pytripsit.ids import factsheet_url, xref_keys
from pytripsit.models import Drug, Interaction

CONFIGS = ("drugs", "combos")


def _drug_row(drug: Drug) -> dict:
    return {
        "slug": drug.slug,
        "pretty_name": drug.pretty_name,
        "aliases": drug.aliases,
        "categories": drug.categories,
        "summary": drug.summary,
        "dose": drug.dose,
        "dose_note": drug.dose_note,
        "duration": drug.duration,
        "onset": drug.onset,
        "after_effects": drug.after_effects,
        "properties": drug.properties,
        "links": drug.links,
        "xref": xref_keys(drug),
        "url": factsheet_url(drug.slug),
    }


def _combo_row(inter: Interaction) -> dict:
    return {
        "category_a": inter.category_a,
        "category_b": inter.category_b,
        "drug_a": inter.drug_a,
        "drug_b": inter.drug_b,
        "status": inter.status,
        "definition": inter.definition,
        "note": inter.note,
        "color": inter.color,
        "found": inter.found,
    }


def iter_rows(config: str, *, limit: Optional[int] = None,
              exemplars: Optional[Dict[str, str]] = None) -> Iterator[dict]:
    """Yield flat dataset rows for *config* (``"drugs"`` or ``"combos"``).

    Args:
        config: which dataset config to build.
        limit: cap on rows emitted (handy for validation).
        exemplars: override the category→exemplar drug map (combos only).
    """
    if config == "drugs":
        gen = (_drug_row(d) for d in api.get_all_drugs())
    elif config == "combos":
        gen = (_combo_row(i) for i in api.category_matrix(exemplars))
    else:
        raise ValueError(f"unknown config {config!r}; expected one of {CONFIGS}")
    for n, row in enumerate(gen):
        if limit is not None and n >= limit:
            break
        yield row


def export_jsonl(config: str, path: str, *, limit: Optional[int] = None,
                 exemplars: Optional[Dict[str, str]] = None,
                 verbose: bool = False) -> int:
    """Stream *config* rows to a JSONL file. Returns the row count written."""
    written = 0
    rows = iter_rows(config, limit=limit, exemplars=exemplars)
    # Fetch before the file is opened: a failed request must not empty it.
    first = list(islice(rows, 1))
    with open(path, "w", encoding="utf-8") as fh:
        for row in chain(first, rows):
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            written += 1
            if verbose and written % 50 == 0:
                print(f"  {config}: {written} rows")
    if verbose:
        print(f"wrote {written} {config} rows -> {path}")
    return written


def export_all(out_dir: str, *, verbose: bool = True) -> Dict[str, int]:
    """Export every config into ``{out_dir}/<config>.jsonl``. Returns counts."""
    import os

    os.makedirs(out_dir, exist_ok=True)
    counts: Dict[str, int] = {}
    for config in CONFIGS:
        path = os.path.join(out_dir, f"{config}.jsonl")
        counts[config] = export_jsonl(config, path, verbose=verbose)
    return counts


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build TripSit HF datasets (drugs / combos).")
    parser.add_argument("config", choices=(*CONFIGS, "all"),
                        help="dataset config to export")
    parser.add_argument("--out", help="output .jsonl file (or dir for 'all')")
    parser.add_argument("--limit", type=int, default=None,
                        help="cap on rows (validation)")
    parser.add_argument("--delay", type=float, default=None,
                        help="seconds between HTTP requests (TripSit rate-limits)")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if args.delay is not None:
        from pytripsit import transport
        transport.set_delay(args.delay)

    verbose = not args.quiet
    if args.config == "all":
        out = args.out or "tripsit_dataset"
        counts = export_all(out, verbose=verbose)
        if verbose:
            print("done:", counts)
        return 0

    out = args.out or f"{args.config}.jsonl"
    export_jsonl(args.config, out, limit=args.limit, verbose=verbose)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
