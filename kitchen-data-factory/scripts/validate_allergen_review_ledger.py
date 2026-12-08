#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validate Ntaybo's ingredient allergen review ledger against the ingredient catalogue.

Read-only: never edits the catalogue, ledger, or live database.
Run from project root:
  python kitchen-data-factory/scripts/validate_allergen_review_ledger.py

Strict release-gate mode (fails while any ingredient is pending):
  python kitchen-data-factory/scripts/validate_allergen_review_ledger.py --strict
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INGREDIENTS = ROOT / "kitchen-data-factory" / "data" / "ingredients" / "tunisian_ingredients_expanded.json"
LEDGER = ROOT / "kitchen-data-factory" / "reviews" / "ingredient_allergen_review_ledger.csv"

REQUIRED_COLUMNS = {
    "ingredient_id", "canonical_name", "name_ar", "name_fr", "category",
    "existing_allergen_tags", "review_status", "reviewed_by", "reviewed_on",
    "evidence_source", "review_notes",
}
ALLOWED_STATUSES = {
    "pending_review",
    "reviewed_contains_allergen",
    "reviewed_no_known_major_allergen",
    "needs_supplier_or_label_check",
    "needs_expert_review",
}
ALLOWED_ALLERGEN_TAGS = {
    "gluten", "crustaceans", "eggs", "fish", "peanuts", "soybeans",
    "dairy", "nuts", "celery", "mustard", "sesame", "sulphites",
    "lupin", "molluscs",
}


def fail(message: str) -> None:
    print(f"ERROR: {message}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only allergen review ledger validator.")
    parser.add_argument("--strict", action="store_true",
                        help="Return failure while any ingredient remains pending or incomplete.")
    args = parser.parse_args()

    print("=" * 68)
    print("NTAYBO | ALLERGEN REVIEW LEDGER VALIDATION")
    print("=" * 68)

    print("[1/5] Checking source files...")
    for path in (INGREDIENTS, LEDGER):
        if not path.is_file():
            fail(f"Missing file: {path}")
            return 2

    print("[2/5] Loading ingredient catalogue...")
    try:
        ingredients = json.loads(INGREDIENTS.read_text(encoding="utf-8-sig"))
        if not isinstance(ingredients, list):
            raise ValueError("ingredient JSON root must be a list")
    except Exception as exc:
        fail(f"Cannot load ingredient JSON: {exc}")
        return 2

    source_by_id = {}
    for item in ingredients:
        if not isinstance(item, dict) or not item.get("id"):
            fail("Invalid ingredient record or missing id.")
            return 2
        if item["id"] in source_by_id:
            fail(f"Duplicate ingredient ID in source: {item['id']}")
            return 2
        source_by_id[item["id"]] = item

    print(f"      Loaded {len(source_by_id)} unique ingredient IDs.")

    print("[3/5] Loading review ledger...")
    try:
        with LEDGER.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            columns = set(reader.fieldnames or [])
            missing_columns = REQUIRED_COLUMNS - columns
            if missing_columns:
                fail("Missing ledger columns: " + ", ".join(sorted(missing_columns)))
                return 2
            rows = list(reader)
    except Exception as exc:
        fail(f"Cannot load ledger CSV: {exc}")
        return 2

    print(f"      Loaded {len(rows)} ledger rows.")

    print("[4/5] Comparing IDs, names, tags and review states...")
    errors = []
    seen = set()
    statuses = Counter()
    tag_counts = Counter()
    pending = 0

    for line_number, row in enumerate(rows, start=2):
        ingredient_id = (row.get("ingredient_id") or "").strip()
        if not ingredient_id:
            errors.append(f"CSV line {line_number}: missing ingredient_id")
            continue
        if ingredient_id in seen:
            errors.append(f"CSV line {line_number}: duplicate ID {ingredient_id}")
            continue
        seen.add(ingredient_id)

        source = source_by_id.get(ingredient_id)
        if source is None:
            errors.append(f"CSV line {line_number}: unknown ingredient ID {ingredient_id}")
            continue

        for field, source_field in (
            ("canonical_name", "canonical_name"),
            ("name_ar", "name_ar"),
            ("name_fr", "name_fr"),
            ("category", "category"),
        ):
            if (row.get(field) or "").strip() != str(source.get(source_field) or "").strip():
                errors.append(f"{ingredient_id}: stale or mismatched {field}")

        expected_tags = set(source.get("allergens") or [])
        ledger_tags = {
            tag.strip() for tag in (row.get("existing_allergen_tags") or "").split("|")
            if tag.strip()
        }
        if ledger_tags != expected_tags:
            errors.append(f"{ingredient_id}: allergen tags differ from source catalogue")

        unknown_tags = ledger_tags - ALLOWED_ALLERGEN_TAGS
        if unknown_tags:
            errors.append(f"{ingredient_id}: unknown allergen tags: {', '.join(sorted(unknown_tags))}")
        tag_counts.update(ledger_tags)

        status = (row.get("review_status") or "").strip()
        if status not in ALLOWED_STATUSES:
            errors.append(f"{ingredient_id}: invalid review_status {status!r}")
            continue
        statuses[status] += 1

        if status == "pending_review":
            pending += 1
        else:
            required_evidence = ("reviewed_by", "reviewed_on", "evidence_source")
            missing = [field for field in required_evidence if not (row.get(field) or "").strip()]
            if missing:
                errors.append(f"{ingredient_id}: reviewed status missing {', '.join(missing)}")

        if status == "reviewed_contains_allergen" and not ledger_tags:
            errors.append(f"{ingredient_id}: contains-allergen status has no allergen tags")

    missing_ids = set(source_by_id) - seen
    extra_ids = seen - set(source_by_id)
    if missing_ids:
        errors.append(f"Ledger missing {len(missing_ids)} ingredient IDs")
    if extra_ids:
        errors.append(f"Ledger contains {len(extra_ids)} unknown ingredient IDs")

    print("[5/5] Results")
    print(f"      Catalogue ingredients: {len(source_by_id)}")
    print(f"      Ledger rows:           {len(rows)}")
    print(f"      Pending review:        {pending}")
    for status, count in sorted(statuses.items()):
        print(f"      {status}: {count}")
    print("      Allergen tags:")
    for tag, count in sorted(tag_counts.items()):
        print(f"        {tag}: {count}")

    if errors:
        print(f"\nFAILED: {len(errors)} validation issue(s).")
        for item in errors[:100]:
            print(f"  - {item}")
        if len(errors) > 100:
            print(f"  ... plus {len(errors) - 100} more")
        return 1

    if args.strict and pending:
        print(f"\nNOT READY: {pending} ingredients are still pending review.")
        return 1

    print("\nPASS: Ledger structure and source consistency are valid.")
    if pending:
        print("NOTE: This is a structural pass only; allergen review is not complete.")
        print("      Use --strict for the release gate.")
    else:
        print("All ingredient rows have a non-pending review status.")
    print("No files or database records were modified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
