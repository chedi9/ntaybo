#!/usr/bin/env python3
"""Ntaybo archive diagnostic report v2. Read-only; never edits staging/live data."""
from pathlib import Path
from collections import Counter
import csv, json, time, sys

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
REPORT_DIR = ROOT / "data" / "imports" / "open_recipe_archive"
OUT = REPORT_DIR / "diagnostic_report_v2.txt"

def say(s=""):
    print(s)

def load_json(path):
    with path.open("r", encoding="utf-8-sig") as f:
        return json.load(f)

def records_from(obj):
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        for k in ("recipes", "records", "items", "data", "staged_recipes"):
            if isinstance(obj.get(k), list):
                return obj[k]
    return []

def val(row, *keys, default=""):
    if not isinstance(row, dict):
        return default
    for k in keys:
        if k in row and row[k] not in (None, ""):
            return row[k]
    low = {str(k).lower(): k for k in row}
    for k in keys:
        real = low.get(k.lower())
        if real is not None and row[real] not in (None, ""):
            return row[real]
    return default

def txt(x, n=180):
    if isinstance(x, (dict, list)):
        x = json.dumps(x, ensure_ascii=False)
    s = " ".join(str(x).replace("\x00", "").split())
    return s if len(s) <= n else s[:n-3] + "..."

def read_csv(path, max_rows=0):
    if not path.exists():
        return [], [], 0
    rows = []
    total = 0
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        for row in reader:
            total += 1
            if max_rows == 0 or len(rows) < max_rows:
                rows.append(row)
    return headers, rows, total

def likely_columns(headers, terms):
    found = []
    for h in headers:
        hl = h.lower()
        if any(t in hl for t in terms):
            found.append(h)
    return found

def compact_csv_section(path, label, sample_n=8):
    headers, rows, total = read_csv(path, max_rows=sample_n)
    out = [f"{label}: {total:,} rows", "Columns: " + (", ".join(headers) if headers else "(none/missing)")]
    if not rows:
        out.append("(No sample rows or file missing)")
        return "\n".join(out)
    for i, row in enumerate(rows, 1):
        pairs = []
        for h in headers[:9]:
            if row.get(h):
                pairs.append(f"{h}={txt(row[h], 145)}")
        out.append(f"{i}. " + " | ".join(pairs))
    return "\n".join(out)

def main():
    start = time.monotonic()
    say("Ntaybo Archive Diagnostic Report v2")
    say(f"Folder: {REPORT_DIR}")
    summary_file = REPORT_DIR / "archive_import_summary.json"
    staging_file = REPORT_DIR / "archive_recipes_staging.json"
    if not summary_file.exists():
        say(f"ERROR: Missing {summary_file}")
        return 1

    say("[1/5] Reading summary and staging JSON...")
    summary = load_json(summary_file)
    recipes = records_from(load_json(staging_file)) if staging_file.exists() else []
    say(f"      Staged recipes loaded: {len(recipes):,}")

    say("[2/5] Reading unmatched ingredient CSV...")
    uh, ur, ut = read_csv(REPORT_DIR / "archive_ingredients_unmatched.csv", 12)
    say("[3/5] Reading duplicate candidate CSV...")
    dh, dr, dt = read_csv(REPORT_DIR / "archive_duplicate_candidates.csv", 12)
    say("[4/5] Reading parse error CSV...")
    eh, er, et = read_csv(REPORT_DIR / "archive_parse_errors.csv", 8)

    lines = []
    add = lines.append
    add("=" * 72)
    add("NTAYBO OPEN RECIPE ARCHIVE - DIAGNOSTIC REPORT V2")
    add("=" * 72)
    add(f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    add(f"Mode: {summary.get('mode', 'unknown')}")
    add("")
    add("A. SUMMARY")
    for k in ("markdown_files_selected", "files_seen", "recipes_parsed",
              "skipped_too_large", "parse_errors", "existing_recipe_count",
              "ingredient_catalogue_count", "ingredient_exact_alias_lookup_count",
              "recipes_with_existing_title_match", "recipes_with_archive_title_match",
              "recipes_with_unmatched_ingredients", "unmatched_ingredient_rows"):
        if k in summary:
            add(f"{k}: {summary[k]}")
    add("Review buckets:")
    for k, v in summary.get("review_buckets", {}).items():
        add(f"  {k}: {v}")
    add("")
    add("B. STAGING FIELD NAMES")
    if recipes:
        add(", ".join(recipes[0].keys()))
    else:
        add("No records found")
    add("")
    add("C. RECIPE EXAMPLES (CORRECT TITLE FIELDS)")
    if recipes:
        # Show up to 2 examples from each review bucket, with title_original.
        by_bucket = {}
        for r in recipes:
            b = val(r, "review_bucket", default="(unknown)")
            by_bucket.setdefault(str(b), []).append(r)
        idx = 0
        for bucket in sorted(by_bucket):
            for r in by_bucket[bucket][:2]:
                idx += 1
                title = val(r, "title_original", "title", "name", default="(missing title)")
                ingredients = r.get("ingredients", [])
                steps = r.get("steps", [])
                if isinstance(ingredients, list):
                    ing = " ; ".join(txt(val(x, "original_text", "ingredient_name", default=x), 105) for x in ingredients[:4])
                else:
                    ing = txt(ingredients, 350)
                if isinstance(steps, list):
                    st = " ; ".join(txt(val(x, "instruction_original", "text", default=x), 105) for x in steps[:2])
                else:
                    st = txt(steps, 250)
                add(f"{idx}. {txt(title, 130)}")
                add(f"   bucket={bucket} | collection={txt(val(r, 'source_collection', default='?'), 55)} | id={txt(val(r, 'id'), 55)}")
                add(f"   ingredients: {ing}")
                add(f"   steps: {st}")
    else:
        add("No recipes found")
    add("")
    add("D. UNMATCHED INGREDIENT CSV")
    add(f"Total rows: {ut:,}")
    add("Columns: " + (", ".join(uh) if uh else "(none/missing)"))
    # Show first 12 rows and identify the likely ingredient-name field.
    name_cols = likely_columns(uh, ("ingredient", "name", "raw_text", "original_text"))
    add("Likely name columns: " + (", ".join(name_cols) if name_cols else "(could not infer; inspect columns)"))
    for i, row in enumerate(ur, 1):
        pairs = [f"{h}={txt(row.get(h,''), 130)}" for h in uh[:8] if row.get(h)]
        add(f"{i}. " + " | ".join(pairs))
    add("")
    add("E. DUPLICATE CANDIDATE CSV")
    add(f"Total rows: {dt:,}")
    add("Columns: " + (", ".join(dh) if dh else "(none/missing)"))
    for i, row in enumerate(dr, 1):
        pairs = [f"{h}={txt(row.get(h,''), 130)}" for h in dh[:9] if row.get(h)]
        add(f"{i}. " + " | ".join(pairs))
    add("")
    add("F. PARSE ERRORS")
    add(f"Total rows: {et:,}")
    add("Columns: " + (", ".join(eh) if eh else "(none/missing)"))
    for i, row in enumerate(er, 1):
        pairs = [f"{h}={txt(row.get(h,''), 130)}" for h in eh[:7] if row.get(h)]
        add(f"{i}. " + " | ".join(pairs))
    add("")
    add("G. COLLECTIONS (TOP 12)")
    for name, count in sorted(summary.get("collection_counts", {}).items(), key=lambda x: -x[1])[:12]:
        add(f"{name}: {count}")
    add("")
    add("H. SAFETY / IMPORT NOTE")
    add("This diagnostic only reads staging reports. It does not modify staging or live data.")
    add("All records remain pending review. Do not import until parsing, duplicate and safety")
    add("rules are validated.")
    add("")
    add(f"Elapsed: {time.monotonic()-start:.1f}s")
    text = "\n".join(lines)
    OUT.write_text(text, encoding="utf-8")
    say("[5/5] Report written.")
    say(f"Output: {OUT}")
    say(f"Size: {OUT.stat().st_size:,} bytes")
    say("Open diagnostic_report_v2.txt and paste its full contents here.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
