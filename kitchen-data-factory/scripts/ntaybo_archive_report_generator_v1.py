#!/usr/bin/env python3
# Ntaybo Open Recipe Archive - compact diagnostic report generator
# Reads importer reports only. Does not modify the staging files or live database.

from __future__ import annotations
import csv
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
REPORT_DIR = PROJECT_ROOT / "data" / "imports" / "open_recipe_archive"
OUTPUT = REPORT_DIR / "diagnostic_report.txt"
MAX_REPORT_CHARS = 24000
SAMPLE_RECIPES = 24
SAMPLE_DUPLICATES = 15
SAMPLE_UNMATCHED = 25
SAMPLE_ERRORS = 15
RNG = random.Random(20261207)

def progress(stage, done=None, total=None, started=None):
    if done is not None and total:
        pct = min(100, int(done * 100 / total))
        width = 24
        filled = int(width * pct / 100)
        bar = "#" * filled + "-" * (width - filled)
        elapsed = time.monotonic() - started if started else 0
        sys.stdout.write(f"\r[{bar}] {pct:3d}%  {stage}  {elapsed:5.1f}s")
    else:
        sys.stdout.write(f"\n>> {stage}\n")
    sys.stdout.flush()

def read_json(path):
    with path.open("r", encoding="utf-8-sig") as f:
        return json.load(f)

def get_records(obj):
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        for key in ("recipes", "records", "items", "data", "staged_recipes"):
            val = obj.get(key)
            if isinstance(val, list):
                return val
    return []

def first_value(row, names, default=""):
    if not isinstance(row, dict):
        return default
    lowered = {str(k).lower(): k for k in row}
    for name in names:
        key = lowered.get(name.lower())
        if key is not None and row.get(key) not in (None, ""):
            return row.get(key)
    return default

def short(value, limit=260):
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    text = " ".join(str(value).replace("\x00", "").split())
    return text if len(text) <= limit else text[:limit - 3] + "..."

def read_csv_info(path, sample_limit=0, freq_fields=()):
    info = {"headers": [], "rows": 0, "samples": [], "frequencies": {}}
    if not path.exists():
        return info
    counters = {field: Counter() for field in freq_fields}
    reservoir = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        info["headers"] = reader.fieldnames or []
        for row in reader:
            info["rows"] += 1
            for field in freq_fields:
                value = first_value(row, (field,))
                if value:
                    counters[field][short(value, 100)] += 1
            if sample_limit:
                if len(reservoir) < sample_limit:
                    reservoir.append(row)
                else:
                    j = RNG.randrange(info["rows"])
                    if j < sample_limit:
                        reservoir[j] = row
    info["samples"] = reservoir
    info["frequencies"] = {k: c.most_common(15) for k, c in counters.items()}
    return info

def recipe_sample(records):
    if not records:
        return []
    # Prefer variety across review buckets and source collections.
    groups = {}
    for r in records:
        bucket = str(first_value(r, ("review_bucket", "review_status", "bucket"), "(unknown)"))
        groups.setdefault(bucket, []).append(r)
    selected = []
    for bucket in sorted(groups):
        candidates = groups[bucket]
        RNG.shuffle(candidates)
        selected.extend(candidates[:max(2, SAMPLE_RECIPES // max(1, len(groups)))])
    if len(selected) < SAMPLE_RECIPES:
        remaining = [r for r in records if r not in selected]
        RNG.shuffle(remaining)
        selected.extend(remaining[:SAMPLE_RECIPES-len(selected)])
    return selected[:SAMPLE_RECIPES]

def recipe_block(r, index):
    title = first_value(r, ("title", "name", "recipe_title"), "(no title)")
    collection = first_value(r, ("collection", "source_collection", "category"), "(unknown)")
    bucket = first_value(r, ("review_bucket", "review_status", "bucket"), "(unknown)")
    rid = first_value(r, ("id", "recipe_id", "source_id"), "")
    ingredients = first_value(r, ("ingredients", "ingredient_lines", "raw_ingredients"), [])
    instructions = first_value(r, ("instructions", "steps", "directions", "method"), [])
    flags = first_value(r, ("flags", "review_flags", "warnings", "safety_flags"), [])
    if isinstance(ingredients, list):
        ing_text = " | ".join(short(x, 150) for x in ingredients[:8])
        if len(ingredients) > 8:
            ing_text += f" | ... (+{len(ingredients)-8} more)"
    else:
        ing_text = short(ingredients, 850)
    if isinstance(instructions, list):
        step_text = " | ".join(short(x, 130) for x in instructions[:3])
    else:
        step_text = short(instructions, 450)
    return (f"{index}. {short(title, 160)}\n"
            f"   collection={short(collection,70)} | bucket={short(bucket,50)} | id={short(rid,70)}\n"
            f"   flags={short(flags,220)}\n"
            f"   ingredients: {ing_text or '(not found in detected field)'}\n"
            f"   instructions: {step_text or '(not found in detected field)'}")

def csv_sample_block(rows, fields, limit):
    lines = []
    for i, row in enumerate(rows[:limit], 1):
        vals = []
        for field in fields:
            value = first_value(row, (field,))
            if value != "":
                vals.append(f"{field}={short(value, 180)}")
        if not vals:
            vals = [f"{k}={short(v,180)}" for k, v in list(row.items())[:6]]
        lines.append(f"{i}. " + " | ".join(vals))
    return "\n".join(lines) if lines else "(no rows found)"

def main():
    started = time.monotonic()
    print("Ntaybo Archive Diagnostic Report Generator")
    print(f"Input folder: {REPORT_DIR}")
    print("This tool only reads reports and writes diagnostic_report.txt.")
    summary_path = REPORT_DIR / "archive_import_summary.json"
    staging_path = REPORT_DIR / "archive_recipes_staging.json"
    unmatched_path = REPORT_DIR / "archive_ingredients_unmatched.csv"
    duplicates_path = REPORT_DIR / "archive_duplicate_candidates.csv"
    errors_path = REPORT_DIR / "archive_parse_errors.csv"

    if not summary_path.exists():
        print(f"\nERROR: Missing {summary_path}")
        print("Run ntaybo_archive_importer_v1.py first.")
        return 1

    progress("Reading summary")
    summary = read_json(summary_path)

    progress("Reading staged recipes")
    recipes = get_records(read_json(staging_path)) if staging_path.exists() else []

    progress("Scanning unmatched ingredient report")
    unmatched = read_csv_info(
        unmatched_path, SAMPLE_UNMATCHED,
        ("ingredient_name", "ingredient", "raw_ingredient", "normalized_name", "collection")
    )

    progress("Scanning duplicate candidates")
    duplicates = read_csv_info(
        duplicates_path, SAMPLE_DUPLICATES,
        ("title", "existing_title", "matched_title", "match_type", "collection", "reason")
    )

    progress("Scanning parse errors")
    errors = read_csv_info(errors_path, SAMPLE_ERRORS, ("file", "path", "error", "reason"))

    lines = []
    def add(section):
        lines.append(section)
    add("=" * 76)
    add("NTAYBO - OPEN RECIPE ARCHIVE DIAGNOSTIC REPORT")
    add("=" * 76)
    add(f"Generated locally: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    add(f"Archive ZIP: {summary.get('zip_path', '(not recorded)')}")
    add(f"Mode: {summary.get('mode', '(unknown)')}")
    add("")
    add("1. IMPORT SUMMARY")
    for key in ("markdown_files_selected", "files_seen", "recipes_parsed",
                "skipped_too_large", "parse_errors", "uncompressed_bytes_read",
                "existing_recipe_count", "ingredient_catalogue_count",
                "ingredient_exact_alias_lookup_count", "recipes_with_existing_title_match",
                "recipes_with_archive_title_match", "recipes_with_unmatched_ingredients",
                "unmatched_ingredient_rows"):
        if key in summary:
            add(f"  {key}: {summary[key]}")
    add("  review_buckets:")
    for k, v in summary.get("review_buckets", {}).items():
        add(f"    {k}: {v}")
    add("")
    add("2. SOURCE COLLECTION COUNTS")
    for name, count in sorted(summary.get("collection_counts", {}).items(),
                              key=lambda x: (-x[1], x[0])):
        add(f"  {name}: {count}")
    add("")
    add("3. STAGING JSON STRUCTURE")
    add(f"  staged records readable: {len(recipes)}")
    if recipes:
        add("  first record field names: " + ", ".join(str(k) for k in list(recipes[0].keys())[:80]))
        add("  sample recipes (varied by review bucket where possible):")
        for i, r in enumerate(recipe_sample(recipes), 1):
            add(recipe_block(r, i))
    else:
        add("  Could not identify a recipe list in staging JSON. Inspect the JSON structure.")
    add("")
    add("4. UNMATCHED INGREDIENT REPORT")
    add(f"  rows scanned: {unmatched['rows']}")
    add("  columns: " + ", ".join(unmatched["headers"]))
    for field, counts in unmatched["frequencies"].items():
        if counts:
            add(f"  most common values for {field}:")
            for value, count in counts[:12]:
                add(f"    {count} x {value}")
    add("  representative rows:")
    add(csv_sample_block(unmatched["samples"], unmatched["headers"], SAMPLE_UNMATCHED))
    add("")
    add("5. DUPLICATE CANDIDATES")
    add(f"  rows scanned: {duplicates['rows']}")
    add("  columns: " + ", ".join(duplicates["headers"]))
    add("  representative rows:")
    add(csv_sample_block(duplicates["samples"], duplicates["headers"], SAMPLE_DUPLICATES))
    add("")
    add("6. PARSE ERRORS")
    add(f"  rows scanned: {errors['rows']}")
    add("  columns: " + ", ".join(errors["headers"]))
    add(csv_sample_block(errors["samples"], errors["headers"], SAMPLE_ERRORS))
    add("")
    add("7. IMPORTER LIMITATIONS (FROM SUMMARY)")
    for limitation in summary.get("important_limitations", []):
        add(f"  - {limitation}")
    add("")
    add("8. SAFETY")
    add("  This report generator did not change staging files or the live Ntaybo database.")
    add("  Do not import recipes until duplicate, ingredient, quality and special-review")
    add("  samples have been assessed.")
    report = "\n".join(lines)
    if len(report) > MAX_REPORT_CHARS:
        report = report[:MAX_REPORT_CHARS] + "\n\n[REPORT TRUNCATED TO KEEP IT EASY TO COPY/PASTE]\n"
    OUTPUT.write_text(report, encoding="utf-8")
    elapsed = time.monotonic() - started
    print(f"\n\nDONE in {elapsed:.1f}s")
    print(f"Report: {OUTPUT}")
    print(f"Report size: {OUTPUT.stat().st_size:,} bytes")
    print("\nOpen diagnostic_report.txt and copy its contents into ChatGPT.")
    print("The report may contain recipe text from the archive; review it before sharing.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
