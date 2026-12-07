#!/usr/bin/env python3
"""
Ntaybo Open Recipe Archive v2 - local diagnostic auditor
Reads the v2 staging CSV, summary JSON, and source ZIP.
Writes compact reports beside the script under diagnostics/.
Never edits staging files or the live Ntaybo database.
"""

from __future__ import annotations

import csv
import json
import re
import sys
import time
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
IMPORT_DIR = PROJECT_ROOT / "data" / "imports" / "open_recipe_archive_v2"
SUMMARY_PATH = IMPORT_DIR / "archive_import_summary_v2.json"
CSV_PATH = IMPORT_DIR / "archive_recipes_staging_v2.csv"
ZIP_PATH = SCRIPT_DIR / "open-recipe-archive-main.zip"
OUT_DIR = SCRIPT_DIR / "open_recipe_archive_diagnostics"
OUT_JSON = OUT_DIR / "archive_diagnostic_report.json"
OUT_TXT = OUT_DIR / "archive_diagnostic_report.txt"

ALCOHOL_TERMS = re.compile(
    r"\b(absinthe|alcohol|ale|beer|brandy|champagne|cider|gin|liqueur|"
    r"madeira|rum|sherry|spirits?|stout|vermouth|vodka|whisk(?:y|ey)|wine)\b",
    re.I,
)
PRESERVATION_TERMS = re.compile(
    r"\b(cure|curing|cured|preserv(?:e|es|ed|ing)|pickl(?:e|es|ed|ing)|"
    r"saltpetre|saltpeter|smok(?:e|ed|ing)|bottl(?:e|es|ed|ing)|"
    r"canning|ferment(?:ed|ation|ing))\b",
    re.I,
)
SUSPECT_NONRECIPE = re.compile(
    r"\b(license|licence|copyright|readme|table of contents|contents)\b", re.I
)


def progress(done: int, total: int, label: str, started: float) -> None:
    total = max(total, 1)
    pct = min(100, int(done * 100 / total))
    width = 24
    filled = int(width * pct / 100)
    bar = "#" * filled + "-" * (width - filled)
    elapsed = time.time() - started
    print(f"\r[{bar}] {pct:3d}% | {label} | {elapsed:5.1f}s", end="", flush=True)


def load_json(path: Path):
    with path.open("r", encoding="utf-8-sig") as f:
        return json.load(f)


def as_json(value):
    if value is None:
        return None
    if isinstance(value, (dict, list)):
        return value
    if not isinstance(value, str):
        return value
    text = value.strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except Exception:
        return value


def flatten(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)):
        return " ".join(flatten(x) for x in value)
    if isinstance(value, dict):
        return " ".join(flatten(v) for v in value.values())
    return str(value)


def get_field(row, *names, default=""):
    low = {str(k).lower(): v for k, v in row.items()}
    for name in names:
        if name.lower() in low:
            return low[name.lower()]
    return default


def short(value, limit=220):
    s = re.sub(r"\s+", " ", flatten(value)).strip()
    return s if len(s) <= limit else s[: limit - 3] + "..."


def main():
    started = time.time()
    print("=" * 76)
    print("NTAYBO OPEN RECIPE ARCHIVE - AUTOMATIC DIAGNOSTIC AUDIT")
    print("=" * 76)

    missing = [p for p in (SUMMARY_PATH, CSV_PATH, ZIP_PATH) if not p.exists()]
    if missing:
        print("\nRequired file(s) not found:")
        for p in missing:
            print(f" - {p}")
        print("\nKeep this script in the scripts folder and check that the v2 outputs exist.")
        return 2

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print("\n[1/4] Reading importer summary...")
    summary = load_json(SUMMARY_PATH)

    print("[2/4] Auditing staged recipe records...")
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        rows = list(reader)

    collections = Counter()
    buckets = Counter()
    duplicate_statuses = Counter()
    quality_flags = Counter()
    safety_flags = Counter()
    extraction_methods = Counter()
    zero_ingredient = []
    zero_instruction = []
    all_unmatched_examples = []
    all_unmapped_recipes = []
    title_safety_candidates = []
    suspicious_titles = []
    ingredient_count_total = 0
    instruction_count_total = 0
    mapped_total = 0
    unmatched_total = 0
    records_with_unmatched = 0
    records_with_no_steps = 0
    records_with_no_ingredients = 0
    duplicate_examples = []
    special_examples = []
    recipe_samples = []

    for i, row in enumerate(rows, 1):
        title = get_field(row, "title", "title_original")
        collection = get_field(row, "collection", "source_collection", default="(missing)")
        collections[collection or "(missing)"] += 1

        bucket = get_field(row, "review_bucket", default="(missing)")
        buckets[bucket or "(missing)"] += 1
        dup = get_field(row, "duplicate_status", default="(missing)")
        duplicate_statuses[dup or "(missing)"] += 1
        method = get_field(row, "extraction_method", default="(missing)")
        extraction_methods[method or "(missing)"] += 1

        qflags = flatten(as_json(get_field(row, "quality_flags")))
        sflags = flatten(as_json(get_field(row, "safety_review_flags")))
        for flag in re.split(r"[|,;]", qflags):
            if flag.strip():
                quality_flags[flag.strip()] += 1
        for flag in re.split(r"[|,;]", sflags):
            if flag.strip():
                safety_flags[flag.strip()] += 1

        try:
            ing_count = int(get_field(row, "ingredient_count", default=0) or 0)
        except Exception:
            ing_count = 0
        try:
            step_count = int(get_field(row, "instruction_count", default=0) or 0)
        except Exception:
            step_count = 0
        try:
            mapped = int(get_field(row, "mapped_ingredients", default=0) or 0)
        except Exception:
            mapped = 0
        try:
            unmatched = int(get_field(row, "unmatched_ingredients", default=0) or 0)
        except Exception:
            unmatched = 0

        ingredient_count_total += ing_count
        instruction_count_total += step_count
        mapped_total += mapped
        unmatched_total += unmatched
        if unmatched:
            records_with_unmatched += 1
            all_unmapped_recipes.append({
                "title": title, "collection": collection,
                "unmatched_count": unmatched, "mapped_count": mapped,
                "bucket": bucket, "path": get_field(row, "source_path"),
            })
        if not ing_count:
            records_with_no_ingredients += 1
            zero_ingredient.append(title)
        if not step_count:
            records_with_no_steps += 1
            zero_instruction.append(title)

        ingredients = as_json(get_field(row, "ingredients"))
        steps = as_json(get_field(row, "steps"))
        ingredient_text = flatten(ingredients)
        step_text = flatten(steps)
        full_text = f"{title} {ingredient_text} {step_text}"

        if ALCOHOL_TERMS.search(full_text) and not ALCOHOL_TERMS.search(sflags):
            title_safety_candidates.append({
                "title": title, "collection": collection,
                "reason": "Alcohol-related term found in title/ingredients/steps but no alcohol flag",
                "matched_text": short(full_text, 260),
            })
        if PRESERVATION_TERMS.search(full_text) and not PRESERVATION_TERMS.search(sflags):
            title_safety_candidates.append({
                "title": title, "collection": collection,
                "reason": "Preservation/curing term found but no preservation flag",
                "matched_text": short(full_text, 260),
            })
        if SUSPECT_NONRECIPE.search(title):
            suspicious_titles.append(title)

        if unmatched and len(all_unmatched_examples) < 35:
            unmatched_raw = get_field(row, "ingredient_catalogue_unmatched")
            all_unmatched_examples.append({
                "title": title,
                "unmatched_count": unmatched,
                "unmatched_items": short(as_json(unmatched_raw), 450),
            })

        if dup and dup.lower() not in ("", "none", "no_exact_title_match", "not_duplicate"):
            if len(duplicate_examples) < 25:
                duplicate_examples.append({
                    "title": title, "status": dup, "collection": collection,
                    "bucket": bucket, "path": get_field(row, "source_path"),
                })

        if bucket == "special_review" and len(special_examples) < 25:
            special_examples.append({
                "title": title, "quality_flags": qflags,
                "safety_flags": sflags, "path": get_field(row, "source_path"),
            })

        if i <= 5:
            recipe_samples.append({
                "title": title,
                "collection": collection,
                "ingredient_count": ing_count,
                "instruction_count": step_count,
                "ingredients_preview": short(ingredients, 350),
                "steps_preview": short(steps, 350),
            })
        if i % 25 == 0 or i == len(rows):
            progress(i, len(rows), f"staged records {i}/{len(rows)}", started)
    print()

    print("[3/4] Checking full ZIP collection coverage...")
    zip_collections = Counter()
    markdown_total = 0
    recipe_markdown_total = 0
    zip_errors = []
    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        names = [n for n in zf.namelist() if n.lower().endswith((".md", ".markdown"))]
        for i, name in enumerate(names, 1):
            markdown_total += 1
            parts = name.replace("\\", "/").split("/")
            lower = [p.lower() for p in parts]
            if "collections" in lower:
                idx = lower.index("collections")
                if len(parts) > idx + 3 and lower[idx + 2] == "recipes":
                    collection = parts[idx + 1]
                    zip_collections[collection] += 1
                    recipe_markdown_total += 1
            if i % 3000 == 0 or i == len(names):
                progress(i, len(names), f"ZIP markdown files {i}/{len(names)}", started)
    print()

    staged_collection_counts = dict(collections)
    archive_collection_counts = dict(zip_collections)
    unrepresented = sorted(set(archive_collection_counts) - set(staged_collection_counts))
    partially_sampled = {
        c: {"archive_recipe_files": archive_collection_counts[c], "staged_records": staged_collection_counts.get(c, 0)}
        for c in archive_collection_counts
        if staged_collection_counts.get(c, 0) and staged_collection_counts[c] < archive_collection_counts[c]
    }

    report = {
        "inputs": {
            "summary_file": str(SUMMARY_PATH),
            "staging_csv": str(CSV_PATH),
            "source_zip": str(ZIP_PATH),
        },
        "importer_summary": summary,
        "staging_audit": {
            "staged_rows": len(rows),
            "csv_columns": fieldnames,
            "collections_in_staging": staged_collection_counts,
            "review_buckets": dict(buckets),
            "duplicate_statuses": dict(duplicate_statuses),
            "quality_flags": dict(quality_flags),
            "safety_flags": dict(safety_flags),
            "extraction_methods": dict(extraction_methods),
            "ingredient_totals": {
                "total_ingredient_rows": ingredient_count_total,
                "mapped": mapped_total,
                "unmatched": unmatched_total,
                "recipes_with_unmatched": records_with_unmatched,
                "unmatched_rate_per_ingredient": round(unmatched_total / max(ingredient_count_total, 1), 4),
            },
            "instruction_totals": {
                "total_steps": instruction_count_total,
                "recipes_without_ingredients": records_with_no_ingredients,
                "recipes_without_instructions": records_with_no_steps,
                "no_ingredient_titles_sample": zero_ingredient[:20],
                "no_instruction_titles_sample": zero_instruction[:20],
            },
            "archive_duplicate_examples": duplicate_examples,
            "special_review_examples": special_examples,
            "unmatched_ingredient_examples": all_unmatched_examples,
            "highest_unmatched_recipes": sorted(all_unmapped_recipes, key=lambda x: x["unmatched_count"], reverse=True)[:20],
            "possible_safety_flag_gaps": title_safety_candidates[:100],
            "possible_nonrecipe_titles": suspicious_titles[:30],
            "first_five_recipe_previews": recipe_samples,
        },
        "full_archive_inventory": {
            "markdown_files": markdown_total,
            "recipe_markdown_files_under_collections": recipe_markdown_total,
            "recipe_files_by_collection": archive_collection_counts,
            "collections_not_represented_in_staging": unrepresented,
            "collections_with_partial_staging": partially_sampled,
        },
        "audit_notes": [
            "This is a diagnostic only; no staging or live database files are modified.",
            "Safety keyword matches are review candidates, not confirmed hazards or confirmed parser defects.",
            "A title duplicate is a candidate only; compare ingredients and instructions before merging.",
            "The staging CSV may contain only a sample; ZIP collection counts represent the full archive.",
        ],
    }

    print("[4/4] Writing compact reports...")
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = []
    def add(s=""):
        lines.append(str(s))

    add("=" * 76)
    add("NTAYBO OPEN RECIPE ARCHIVE - DIAGNOSTIC AUDIT")
    add("=" * 76)
    add(f"Staging rows audited: {len(rows):,}")
    add(f"Full archive Markdown files: {markdown_total:,}")
    add(f"Full archive recipe files in collection folders: {recipe_markdown_total:,}")
    add(f"Collections in full archive: {len(archive_collection_counts)}")
    add(f"Collections represented in staging: {len(staged_collection_counts)}")
    add(f"Elapsed: {time.time() - started:.1f}s")
    add()
    add("REVIEW BUCKETS")
    for k, v in buckets.most_common():
        add(f"  {k}: {v}")
    add()
    add("INGREDIENT MAPPING")
    add(f"  Ingredient rows: {ingredient_count_total}")
    add(f"  Mapped: {mapped_total}")
    add(f"  Unmatched: {unmatched_total}")
    add(f"  Recipes with unmatched items: {records_with_unmatched}/{len(rows)}")
    add(f"  Unmatched share: {unmatched_total / max(ingredient_count_total, 1):.1%}")
    add()
    add("INSTRUCTION / INGREDIENT COMPLETENESS")
    add(f"  Recipes without ingredients: {records_with_no_ingredients}")
    add(f"  Recipes without instructions: {records_with_no_steps}")
    add()
    add("COLLECTION COVERAGE (full archive vs staging)")
    for collection, total in sorted(archive_collection_counts.items(), key=lambda x: (-x[1], x[0])):
        staged = staged_collection_counts.get(collection, 0)
        add(f"  {collection}: {staged}/{total}")
    add()
    add("POSSIBLE SAFETY FLAG GAPS (keyword screening; manual review required)")
    if title_safety_candidates:
        for item in title_safety_candidates[:18]:
            add(f"  - {item['title']} [{item['collection']}]: {item['reason']}")
    else:
        add("  None detected by this basic keyword screen.")
    add()
    add("UNMATCHED INGREDIENT EXAMPLES")
    for item in all_unmatched_examples[:18]:
        add(f"  - {item['title']} ({item['unmatched_count']}): {item['unmatched_items']}")
    add()
    add("DUPLICATE CANDIDATES")
    for item in duplicate_examples[:15]:
        add(f"  - {item['title']} | {item['status']} | {item['path']}")
    add()
    add("TOP UNMATCHED RECIPES")
    for item in sorted(all_unmapped_recipes, key=lambda x: x["unmatched_count"], reverse=True)[:12]:
        add(f"  - {item['title']}: {item['unmatched_count']} unmatched / {item['mapped_count']} mapped")
    add()
    add("IMPORTANT")
    add("  Diagnostic only. No live database or staging files were changed.")
    add("  Keyword flags are candidates, not final safety decisions.")
    add("  Full import is NOT approved by this report.")
    OUT_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\n" + "=" * 76)
    print("DIAGNOSTIC AUDIT COMPLETE")
    print("=" * 76)
    print(f"Staging records audited:       {len(rows):,}")
    print(f"Full archive recipe files:     {recipe_markdown_total:,}")
    print(f"Collections in archive:        {len(archive_collection_counts)}")
    print(f"Collections represented:      {len(staged_collection_counts)}")
    print(f"Unmatched ingredient rows:     {unmatched_total:,}")
    print(f"Possible safety flag gaps:     {len(title_safety_candidates):,}")
    print(f"Recipes without instructions:  {records_with_no_steps:,}")
    print(f"JSON report: {OUT_JSON}")
    print(f"Text report: {OUT_TXT}")
    print("\nNo staging files or live Ntaybo database files were changed.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nAudit cancelled. No source files were modified.")
        raise SystemExit(130)
