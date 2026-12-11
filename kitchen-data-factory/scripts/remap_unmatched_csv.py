#!/usr/bin/env python3
"""Re-resolve an existing archive_unmatched_ingredients_v3.csv with the current resolver.

Why: the full importer run takes a long time. The unmatched CSV already holds every
ingredient line that failed, so re-resolving just that file shows in seconds how much
the current catalogue + resolver recovers, what is still unmatched, and which fallback
matches deserve a human eyeball. Nothing is written back into the importer outputs.

Usage (Windows):
    python remap_unmatched_csv.py "C:\\Users\\awich\\ntaybo_reports\\open_recipe_archive_v3\\archive_unmatched_ingredients_v3.csv" --total-rows 386000

--total-rows is "Total ingredient rows" from the earlier importer summary; with it the
projected overall mapping rate is exact arithmetic, without it only an estimate is shown.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List

BASE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("ntaybo_importer_v3", BASE / "ntaybo_archive_importer_v3.py")
imp = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = imp
_spec.loader.exec_module(imp)

csv.field_size_limit(min(sys.maxsize, 2**31 - 1))


def count_rows_fast(path: Path) -> int:
    """Approximate record count (newline count); only used to size the progress bar."""
    total = 0
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(8 * 1024 * 1024)
            if not chunk:
                break
            total += chunk.count(b"\n")
    return max(1, total - 1)


def pct(a: float, b: float) -> str:
    return f"{(100.0 * a / b):.1f}%" if b else "0.0%"


def top(counter: Counter, n: int) -> List[str]:
    return [f"{count:>7,}  {key}" for key, count in counter.most_common(n)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("unmatched_csv", type=Path)
    ap.add_argument("--ingredients", type=Path, default=imp.INGREDIENTS_PATH)
    ap.add_argument("--total-rows", type=int, default=0,
                    help="'Total ingredient rows' from the earlier importer run (exact projection)")
    ap.add_argument("--out-dir", type=Path, default=None, help="default: folder of the CSV")
    args = ap.parse_args()

    if not args.unmatched_csv.is_file():
        print(f"File not found: {args.unmatched_csv}")
        return 2
    out_dir = args.out_dir or args.unmatched_csv.parent
    catalogue = json.loads(args.ingredients.read_text(encoding="utf-8"))
    lookup = imp.build_ingredient_lookup(catalogue)
    print(f"Catalogue: {args.ingredients.name} ({len(catalogue):,} entries, {len(lookup):,} lookup keys)")

    approx_rows = count_rows_fast(args.unmatched_csv)
    progress = imp.StageProgress("Re-resolving", approx_rows)
    cache: Dict[str, List] = {}

    rows = 0
    status_rows: Counter = Counter()
    extra_rows_from_compounds = 0
    residual: Counter = Counter()
    by_status_names: Dict[str, Counter] = defaultdict(Counter)
    variant_targets: Counter = Counter()
    n_lines_by_status: Counter = Counter()

    with args.unmatched_csv.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if "ingredient_name" not in (reader.fieldnames or []):
            print(f"Column ingredient_name missing. Header: {reader.fieldnames}")
            return 2
        for row in reader:
            rows += 1
            raw = row.get("ingredient_name") or ""
            comps = imp.resolve_ingredient_phrase(raw, lookup, cache)
            if not comps:
                residual[imp.normalize_text(raw) or "(empty)"] += 1
                status_rows["unmatched"] += 1
            else:
                first = comps[0]
                status_rows[first.status] += 1
                n_lines_by_status[first.status] += 1
                if len(comps) > 1:
                    extra_rows_from_compounds += len(comps) - 1
                if first.status != "mapped_exact_alias":
                    label = imp.normalize_text(raw)
                    target = " + ".join(c.item.get("id", "?") for c in comps)
                    by_status_names[first.status][f"{label}  ->  {target}"] += 1
                    if first.status == "mapped_normalized_variant":
                        variant_targets[first.item.get("id", "?")] += 1
            progress.update(min(rows, approx_rows))
    progress.update(approx_rows, force=True)

    resolved = rows - status_rows["unmatched"]
    lines: List[str] = []
    add = lines.append
    add("NTAYBO REMAP OF UNMATCHED CSV")
    add(f"catalogue={args.ingredients.name} entries={len(catalogue):,}")
    add(f"unmatched rows in file: {rows:,}")
    add(f"now resolved: {resolved:,} ({pct(resolved, rows)})   still unmatched: {status_rows['unmatched']:,} ({pct(status_rows['unmatched'], rows)})")
    add(f"compound lines split into extra rows: +{extra_rows_from_compounds:,}")
    add("by status: " + ", ".join(f"{k}={v:,}" for k, v in sorted(status_rows.items())))
    add("")
    if args.total_rows:
        total = args.total_rows
        previously_mapped = max(0, total - rows)
        new_total = total + extra_rows_from_compounds
        new_mapped = previously_mapped + resolved + extra_rows_from_compounds
        add(f"PROJECTED OVERALL MAPPING RATE (exact, from --total-rows {total:,}):")
        add(f"  before: {pct(previously_mapped, total)}   after: {pct(new_mapped, new_total)}")
        strict = previously_mapped + status_rows["mapped_exact_alias"] + status_rows["mapped_normalized_variant"]
        add(f"  strict (exact + normalized variant only, no alternatives/compounds): {pct(strict, total)}")
    else:
        est_total = round(rows / 0.9)
        est_new = (est_total - rows) + resolved + extra_rows_from_compounds
        add("PROJECTED OVERALL MAPPING RATE (ESTIMATE: assumes the earlier run mapped ~10%; pass --total-rows for exact):")
        add(f"  after: ~{pct(est_new, est_total + extra_rows_from_compounds)}")
    add("")
    add("== TOP 100 STILL-UNMATCHED NAMES ==")
    cum = 0
    res_total = status_rows["unmatched"]
    for i, (name, count) in enumerate(residual.most_common(100), 1):
        cum += count
        add(f"{count:>7,}  {name}" + (f"    [top {i}: {pct(cum, res_total)} of residual]" if i in (10, 25, 50, 100) else ""))
    add("")
    add("== ID HIT COUNTS OF THE NORMALIZED-VARIANT TIER (look for over-collapsing) ==")
    lines.extend(top(variant_targets, 25))
    for status in ("mapped_normalized_variant", "mapped_first_alternative", "mapped_compound_part"):
        add("")
        add(f"== TOP 40 {status.upper()} (raw name -> catalogue id) ==")
        lines.extend(top(by_status_names[status], 40))

    report = "\n".join(lines) + "\n"
    report_path = out_dir / "remap_report.txt"
    residual_path = out_dir / "remap_residual_names.csv"
    report_path.write_text(report, encoding="utf-8")
    with residual_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["name", "rows"])
        writer.writerows(residual.most_common())
    print(report)
    print(f"Saved: {report_path}")
    print(f"Saved: {residual_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
