#!/usr/bin/env python3
"""Rank v4 unmatched ingredient names and prepare conservative review suggestions.

Fuzzy suggestions are for a person to review; this tool never changes mappings.
"""
from __future__ import annotations

import argparse
import csv
import difflib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


NONFOOD_EXACT = {
    "paper", "buttered paper", "white paper", "greased paper", "wax paper",
    "cloth", "twine", "string", "thread", "kitchen string", "skewer", "skewers",
    "toothpick", "toothpicks", "wooden spoon", "napkin", "bag", "muslin",
}
AMBIGUOUS = {
    "meat", "vegetables", "fruit", "sauce", "paste", "gravy", "seasoning",
    "seasonings", "spices", "nuts", "beans", "greens", "fish", "fowl", "game",
}


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", text.casefold())).strip()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-dir", type=Path, required=True, help="v4 output directory")
    ap.add_argument("--catalogue", type=Path, help="ingredient JSON (defaults to the expanded catalogue)")
    ap.add_argument("--output", type=Path, help="CSV path (defaults to run-dir/unmatched_name_audit_v4.csv)")
    args = ap.parse_args()
    root = Path(__file__).resolve().parents[1]
    catalogue_path = args.catalogue or root / "data/ingredients/tunisian_ingredients_expanded.json"
    unmatched_path = args.run_dir / "archive_unmatched_ingredients_v4.csv"
    out_path = args.output or args.run_dir / "unmatched_name_audit_v4.csv"

    catalogue = json.loads(catalogue_path.read_text(encoding="utf-8-sig"))
    alias_to_item: dict[str, dict] = {}
    for item in catalogue:
        names = [item.get(k) for k in ("canonical_name", "name", "name_en", "name_fr", "name_ar")]
        aliases = item.get("aliases") or []
        if isinstance(aliases, str):
            try:
                aliases = json.loads(aliases)
            except Exception:
                aliases = [aliases]
        names.extend(aliases if isinstance(aliases, list) else [])
        for name in names:
            key = norm(str(name or ""))
            if key:
                alias_to_item.setdefault(key, item)

    counts: Counter[str] = Counter()
    examples: dict[str, Counter[str]] = defaultdict(Counter)
    collections: dict[str, Counter[str]] = defaultdict(Counter)
    with unmatched_path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            key = norm(row.get("ingredient_name", ""))
            if not key:
                continue
            counts[key] += 1
            examples[key][row.get("ingredient_original", "")] += 1
            collections[key][row.get("collection", "")] += 1

    aliases = list(alias_to_item)
    rows = []
    for name, count in counts.most_common():
        close = difflib.get_close_matches(name, aliases, n=3, cutoff=0.70)
        candidates = []
        for candidate in close:
            score = difflib.SequenceMatcher(None, name, candidate).ratio()
            item = alias_to_item[candidate]
            candidates.append(f"{item.get('canonical_name','')} [{candidate}; {score:.2f}]")
        if name in {norm(x) for x in NONFOOD_EXACT}:
            category = "likely_nonfood_material_review"
        elif name in AMBIGUOUS:
            category = "ambiguous_generic_review"
        elif re.search(r"\b(?:and a half of|and half of)\b|\b\d+$", name):
            category = "possible_parser_leak"
        elif candidates and max(
            difflib.SequenceMatcher(None, name, candidate).ratio() for candidate in close
        ) >= 0.90:
            category = "high_similarity_alias_review"
        elif count >= 20:
            category = "frequent_catalogue_gap_review"
        else:
            category = "long_tail_review"
        rows.append({
            "ingredient_name": name,
            "unmatched_rows": count,
            "review_category": category,
            "catalogue_suggestions_for_review_only": " | ".join(candidates),
            "common_source_forms": " | ".join(f"{k} ({v})" for k, v in examples[name].most_common(5)),
            "common_collections": " | ".join(f"{k} ({v})" for k, v in collections[name].most_common(5)),
        })

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0]) if rows else ["ingredient_name", "unmatched_rows", "review_category"]
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    by_category = Counter()
    for row in rows:
        by_category[row["review_category"]] += row["unmatched_rows"]
    print(f"Unique unmatched names: {len(rows):,}")
    print(f"Unmatched rows: {sum(counts.values()):,}")
    print(f"Review CSV: {out_path}")
    for category, count in by_category.most_common():
        print(f"{category}: {count:,} rows")
    print("Top review candidates:")
    for row in rows[:30]:
        print(f"{row['unmatched_rows']:>6,}  {row['review_category']:<32} {row['ingredient_name']}")


if __name__ == "__main__":
    main()
