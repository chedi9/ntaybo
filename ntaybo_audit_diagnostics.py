#!/usr/bin/env python3
"""Read-only diagnostics for Ntaybo's recipe audit findings."""
import csv
import json
import time
from collections import Counter, defaultdict
from pathlib import Path

RECIPES = Path("kitchen-data-factory/data/recipes/sample_recipes.json")
OUT_DIR = Path("kitchen-data-factory/data/audits/diagnostics")

def progress(label, current, total, started, width=26):
    total = max(1, total)
    ratio = min(1, current / total)
    filled = int(width * ratio)
    elapsed = int(time.time() - started)
    print(f"\r[{'#' * filled}{'-' * (width-filled)}] {ratio*100:5.1f}% "
          f"{current:,}/{total:,} | {label} | {elapsed}s".ljust(110),
          end="", flush=True)
    if current >= total:
        print()

def missing(v):
    return v is None or (isinstance(v, str) and not v.strip())

def main():
    if not RECIPES.exists():
        raise FileNotFoundError(f"Cannot find {RECIPES.resolve()}")
    print("NTAYBO AUDIT DIAGNOSTICS — READ ONLY")
    print("Loading recipe data...")
    with RECIPES.open("r", encoding="utf-8-sig") as f:
        recipes = json.load(f)
    if not isinstance(recipes, list):
        raise ValueError("Expected recipe JSON root to be a list.")

    by_source = defaultdict(lambda: Counter())
    invalid_cook_values = Counter()
    invalid_cook_examples = []
    missing_quantity_examples = []
    short_step_examples = []
    duplicate_ingredient_examples = []
    no_source = 0

    started = time.time()
    for i, r in enumerate(recipes, 1):
        if not isinstance(r, dict):
            continue
        source = str(r.get("source_name") or "MISSING_SOURCE_NAME").strip()
        if source == "MISSING_SOURCE_NAME":
            no_source += 1
        c = by_source[source]
        c["recipes"] += 1

        for field in ("prep_minutes", "cook_minutes", "default_servings"):
            if missing(r.get(field)):
                c[f"missing_{field}"] += 1

        cook = r.get("cook_minutes")
        if not missing(cook):
            valid = isinstance(cook, (int, float)) and not isinstance(cook, bool) and cook > 0
            if not valid:
                c["invalid_cook_minutes"] += 1
                invalid_cook_values[repr(cook)] += 1
                if len(invalid_cook_examples) < 30:
                    invalid_cook_examples.append({
                        "index": i - 1, "id": r.get("id"), "title_ar": r.get("title_ar"),
                        "title_fr": r.get("title_fr"), "source_name": source,
                        "cook_minutes": cook, "type": type(cook).__name__,
                    })

        ingredients = r.get("ingredients") if isinstance(r.get("ingredients"), list) else []
        c["ingredient_rows"] += len(ingredients)
        missing_qty = 0
        missing_unit = 0
        seen = set()
        repeated = []
        for pos, ing in enumerate(ingredients, 1):
            if not isinstance(ing, dict):
                c["ingredient_rows_not_objects"] += 1
                continue
            iid = str(ing.get("ingredient_id") or "").strip()
            if missing(ing.get("quantity")):
                c["ingredient_rows_missing_quantity"] += 1
                missing_qty += 1
            if missing(ing.get("unit")):
                c["ingredient_rows_missing_unit"] += 1
                missing_unit += 1
            if iid and iid in seen:
                repeated.append(iid)
            if iid:
                seen.add(iid)
        if missing_qty:
            c["recipes_with_missing_ingredient_quantity"] += 1
            if len(missing_quantity_examples) < 30:
                missing_quantity_examples.append({
                    "index": i - 1, "id": r.get("id"), "title_ar": r.get("title_ar"),
                    "title_fr": r.get("title_fr"), "source_name": source,
                    "ingredient_count": len(ingredients),
                    "missing_quantity_count": missing_qty,
                    "missing_unit_count": missing_unit,
                    "ingredients": ingredients[:8],
                })
        if repeated:
            c["recipes_with_repeated_ingredient_ids"] += 1
            if len(duplicate_ingredient_examples) < 20:
                duplicate_ingredient_examples.append({
                    "index": i - 1, "id": r.get("id"), "title_ar": r.get("title_ar"),
                    "source_name": source, "repeated_ingredient_ids": repeated,
                })

        steps = r.get("steps") if isinstance(r.get("steps"), list) else []
        c["step_rows"] += len(steps)
        for step_no, step in enumerate(steps, 1):
            if not isinstance(step, dict):
                continue
            ar = str(step.get("instruction_ar") or "").strip()
            fr = str(step.get("instruction_fr") or "").strip()
            # Same heuristic used in the first audit, included for manual review only.
            if ar and fr and len(ar) < 8 and len(fr) < 8 and len(short_step_examples) < 40:
                short_step_examples.append({
                    "index": i - 1, "id": r.get("id"), "title_ar": r.get("title_ar"),
                    "title_fr": r.get("title_fr"), "source_name": source,
                    "step_number": step.get("step_number", step_no),
                    "instruction_ar": ar, "instruction_fr": fr,
                })
        progress("Analyzing recipes by source", i, len(recipes), started)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for source, c in sorted(by_source.items(), key=lambda x: (-x[1]["recipes"], x[0].casefold())):
        row = {"source_name": source}
        row.update(dict(c))
        rows.append(row)

    csv_path = OUT_DIR / "source_quality_breakdown.csv"
    fields = sorted({k for row in rows for k in row})
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["source_name"] + [x for x in fields if x != "source_name"])
        w.writeheader()
        w.writerows(rows)

    report = {
        "recipe_count": len(recipes),
        "source_count": len(by_source),
        "recipes_missing_source_name": no_source,
        "source_quality_breakdown": rows,
        "invalid_cook_minutes_values": dict(invalid_cook_values),
        "invalid_cook_minutes_examples": invalid_cook_examples,
        "missing_quantity_examples": missing_quantity_examples,
        "short_step_examples_for_manual_review": short_step_examples,
        "repeated_ingredient_examples": duplicate_ingredient_examples,
        "notes": [
            "Read-only: original recipe JSON is not modified.",
            "Missing quantities are counted per ingredient row and per affected recipe.",
            "Short instruction examples are only heuristic flags; they are not automatically bad instructions.",
            "Inspect source-level patterns before deciding on repairs or defaults."
        ]
    }
    json_path = OUT_DIR / "audit_diagnostics.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print("\nDIAGNOSTICS COMPLETE")
    print(f"Recipes: {len(recipes):,}")
    print(f"Sources: {len(by_source):,}")
    print(f"Recipes missing source_name: {no_source:,}")
    print(f"Invalid cook_minutes values: {sum(invalid_cook_values.values()):,}")
    print("\nTop sources by recipe count:")
    for row in rows[:15]:
        print(f"  {row['source_name']}: {row['recipes']:,} recipes; "
              f"missing quantities in {row.get('recipes_with_missing_ingredient_quantity', 0):,}; "
              f"invalid cook time {row.get('invalid_cook_minutes', 0):,}")
    print("\nReports:")
    print(csv_path.resolve())
    print(json_path.resolve())
    print("Original recipe JSON was not modified.")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nDIAGNOSTICS FAILED: {e}")
        raise
