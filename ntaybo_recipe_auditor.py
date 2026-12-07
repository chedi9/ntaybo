#!/usr/bin/env python3
"""
Ntaybo Recipe Auditor
Read-only quality audit for:
  data/recipes/sample_recipes.json
  data/ingredients/tunisian_ingredients.json

Outputs:
  recipe_audit_report.csv
  recipe_audit_summary.json
  recipes_needing_review.json
  duplicate_candidates.csv

No source data is modified.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any



class TerminalProgress:
    """Small dependency-free terminal loader suitable for Windows CMD."""

    def __init__(self, label: str, total: int, width: int = 28):
        self.label = label
        self.total = max(1, total)
        self.width = width
        self.started = time.time()
        self.last_draw = 0.0
        self.current = 0
        self._draw(force=True)

    def update(self, current: int, detail: str = ""):
        self.current = min(current, self.total)
        self._draw(detail=detail)

    def _draw(self, detail: str = "", force: bool = False):
        now = time.time()
        if not force and now - self.last_draw < 0.12 and self.current < self.total:
            return
        self.last_draw = now
        ratio = min(1.0, self.current / self.total)
        filled = int(self.width * ratio)
        bar = "#" * filled + "-" * (self.width - filled)
        elapsed = int(now - self.started)
        line = (
            f"\r[{bar}] {ratio * 100:5.1f}% "
            f"{self.current:,}/{self.total:,} | {self.label} | {elapsed}s"
        )
        if detail:
            line += f" | {detail[:45]}"
        print(line.ljust(145), end="", flush=True)
        if self.current >= self.total:
            print()


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8-sig") as f:
        return json.load(f)


def norm(value: Any) -> str:
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value)).casefold().strip()
    text = re.sub(r"[\u064B-\u065F\u0670]", "", text)  # Arabic diacritics
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def is_nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def valid_positive_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return value > 0


def title_values(recipe: dict) -> list[str]:
    return [norm(recipe.get(k)) for k in ("title_ar", "title_fr", "title", "name") if norm(recipe.get(k))]


def ingredient_signature(recipe: dict) -> tuple:
    rows = []
    for item in recipe.get("ingredients", []) if isinstance(recipe.get("ingredients"), list) else []:
        if not isinstance(item, dict):
            continue
        rows.append((
            norm(item.get("ingredient_id")),
            norm(item.get("quantity")),
            norm(item.get("unit")),
            bool(item.get("is_optional", False)),
        ))
    return tuple(sorted(rows))


def instruction_signature(recipe: dict) -> tuple:
    rows = []
    for step in recipe.get("steps", []) if isinstance(recipe.get("steps"), list) else []:
        if isinstance(step, dict):
            ar = norm(step.get("instruction_ar"))
            fr = norm(step.get("instruction_fr"))
            rows.append((ar, fr))
        else:
            rows.append((norm(step), ""))
    return tuple(rows)


def exact_fingerprint(recipe: dict) -> tuple:
    titles = tuple(sorted(set(title_values(recipe))))
    return titles, ingredient_signature(recipe), instruction_signature(recipe)


def recipe_quality(recipe: Any, index: int, ingredient_by_id: dict, ingredient_ids: set):
    flags: list[str] = []
    warnings: list[str] = []
    if not isinstance(recipe, dict):
        return {
            "index": index, "recipe_id": "", "title_ar": "", "title_fr": "",
            "status": "Incomplete", "quality_score": 0, "flags": ["recipe_not_object"],
            "warnings": [], "ingredient_count": 0, "valid_ingredient_count": 0,
            "step_count": 0, "steps_with_ar": 0, "steps_with_fr": 0,
        }

    rid = str(recipe.get("id") or "")
    title_ar = recipe.get("title_ar") or ""
    title_fr = recipe.get("title_fr") or ""
    ingredients = recipe.get("ingredients")
    steps = recipe.get("steps")

    if not is_nonempty(title_ar) and not is_nonempty(title_fr) and not is_nonempty(recipe.get("title")):
        flags.append("missing_recipe_title")
    if not is_nonempty(title_ar):
        warnings.append("missing_arabic_title")
    if not is_nonempty(title_fr):
        warnings.append("missing_french_title")

    if not isinstance(ingredients, list) or len(ingredients) == 0:
        flags.append("missing_ingredients")
        ingredients = []
    if not isinstance(steps, list) or len(steps) == 0:
        flags.append("missing_steps")
        steps = []

    valid_ingredient_count = 0
    seen_ingredients = set()
    ingredient_ids_in_recipe = []
    for pos, item in enumerate(ingredients, start=1):
        if not isinstance(item, dict):
            flags.append(f"ingredient_{pos}_not_object")
            continue
        iid = str(item.get("ingredient_id") or "").strip()
        if not iid:
            flags.append(f"ingredient_{pos}_missing_id")
        elif iid not in ingredient_ids:
            flags.append(f"ingredient_{pos}_unknown_id:{iid}")
        else:
            valid_ingredient_count += 1
        if iid:
            if iid in seen_ingredients:
                warnings.append(f"duplicate_ingredient_id:{iid}")
            seen_ingredients.add(iid)
            ingredient_ids_in_recipe.append(iid)

        qty = item.get("quantity")
        if qty is None or qty == "":
            warnings.append(f"ingredient_{pos}_missing_quantity")
        elif not valid_positive_number(qty):
            flags.append(f"ingredient_{pos}_invalid_quantity:{qty}")
        unit = item.get("unit")
        if not is_nonempty(unit):
            warnings.append(f"ingredient_{pos}_missing_unit")
        elif norm(unit) in {"none", "null", "n a", "na"}:
            warnings.append(f"ingredient_{pos}_invalid_unit")
        if "is_optional" in item and not isinstance(item["is_optional"], bool):
            warnings.append(f"ingredient_{pos}_optional_not_boolean")

    steps_with_ar = 0
    steps_with_fr = 0
    seen_step_text = set()
    for pos, step in enumerate(steps, start=1):
        if not isinstance(step, dict):
            flags.append(f"step_{pos}_not_object")
            continue
        ar = step.get("instruction_ar")
        fr = step.get("instruction_fr")
        if is_nonempty(ar):
            steps_with_ar += 1
        if is_nonempty(fr):
            steps_with_fr += 1
        if not is_nonempty(ar) and not is_nonempty(fr):
            flags.append(f"step_{pos}_empty")
        if is_nonempty(ar) and len(norm(ar)) < 8 and is_nonempty(fr) and len(norm(fr)) < 8:
            warnings.append(f"step_{pos}_very_short")
        combined = (norm(ar), norm(fr))
        if combined != ("", "") and combined in seen_step_text:
            warnings.append(f"repeated_step:{pos}")
        seen_step_text.add(combined)
        sn = step.get("step_number")
        if sn is not None and (isinstance(sn, bool) or not isinstance(sn, int)):
            warnings.append(f"step_{pos}_number_not_integer")
        duration = step.get("duration_minutes")
        if duration is not None and duration != "" and not valid_positive_number(duration):
            warnings.append(f"step_{pos}_invalid_duration")

    if steps and steps_with_ar == 0:
        warnings.append("no_arabic_instructions")
    if steps and steps_with_fr == 0:
        warnings.append("no_french_instructions")

    for field in ("prep_minutes", "cook_minutes", "default_servings"):
        value = recipe.get(field)
        if value is None or value == "":
            warnings.append(f"missing_{field}")
        elif not valid_positive_number(value):
            flags.append(f"invalid_{field}:{value}")

    if not is_nonempty(recipe.get("source_name")):
        warnings.append("missing_source_name")
    if not is_nonempty(recipe.get("slug")):
        warnings.append("missing_slug")

    # A recipe may be perfectly usable in one language; language omissions are warnings.
    severe_prefixes = ("missing_recipe_title", "missing_ingredients", "missing_steps",
                       "ingredient_", "step_")
    severe_count = len(flags)
    warning_count = len(warnings)
    score = max(0, 100 - severe_count * 12 - warning_count * 3)
    if severe_count:
        status = "Incomplete"
    elif warning_count:
        status = "Needs review"
    else:
        status = "Ready"

    return {
        "index": index,
        "recipe_id": rid,
        "title_ar": str(title_ar),
        "title_fr": str(title_fr),
        "status": status,
        "quality_score": score,
        "flags": flags,
        "warnings": warnings,
        "ingredient_count": len(ingredients),
        "valid_ingredient_count": valid_ingredient_count,
        "step_count": len(steps),
        "steps_with_ar": steps_with_ar,
        "steps_with_fr": steps_with_fr,
    }


def build_duplicate_candidates(recipes: list) -> list[dict]:
    """Generate conservative duplicate candidates with visible progress; never delete or merge."""
    candidates = {}
    title_index = defaultdict(list)
    ingredient_index = defaultdict(list)
    fingerprints = defaultdict(list)

    valid_indices = [i for i, r in enumerate(recipes) if isinstance(r, dict)]
    progress = TerminalProgress("Indexing recipes for duplicates", len(valid_indices))
    for done, i in enumerate(valid_indices, start=1):
        recipe = recipes[i]
        titles = set(title_values(recipe))
        for title in titles:
            title_index[title].append(i)
        ids = {norm(x.get("ingredient_id")) for x in recipe.get("ingredients", [])
               if isinstance(x, dict) and x.get("ingredient_id")}
        for iid in ids:
            ingredient_index[iid].append(i)
        fingerprints[exact_fingerprint(recipe)].append(i)
        progress.update(done, f"recipe index {i + 1}")

    progress = TerminalProgress("Checking exact duplicate groups", len(fingerprints))
    for done, indices in enumerate(fingerprints.values(), start=1):
        if len(indices) > 1:
            for a_pos in range(len(indices)):
                for b_pos in range(a_pos + 1, len(indices)):
                    a, b = indices[a_pos], indices[b_pos]
                    candidates[(a, b)] = ("exact_content_match", 1.0, 1.0)
        progress.update(done, "checking grouped fingerprints")

    # Candidate pool based on shared title tokens or shared ingredient IDs.
    pool = set()
    title_buckets = [v for v in title_index.values() if 1 < len(v) <= 80]
    ingredient_buckets = [v for v in ingredient_index.values() if 1 < len(v) <= 500]
    total_buckets = len(title_buckets) + len(ingredient_buckets)
    progress = TerminalProgress("Building duplicate comparison queue", total_buckets)
    done = 0
    for indices in title_buckets:
        for x in range(len(indices)):
            for y in range(x + 1, len(indices)):
                pool.add(tuple(sorted((indices[x], indices[y]))))
        done += 1
        progress.update(done, f"candidate pairs queued: {len(pool):,}")
    for indices in ingredient_buckets:
        for x in range(len(indices)):
            for y in range(x + 1, len(indices)):
                pool.add(tuple(sorted((indices[x], indices[y]))))
        done += 1
        progress.update(done, f"candidate pairs queued: {len(pool):,}")

    # Score the candidate pairs.
    pairs_to_score = [pair for pair in pool if pair not in candidates]
    progress = TerminalProgress("Comparing possible duplicate recipes", len(pairs_to_score))
    for done, (a, b) in enumerate(pairs_to_score, start=1):
        ra, rb = recipes[a], recipes[b]
        ta, tb = title_values(ra), title_values(rb)
        title_sim = max((SequenceMatcher(None, x, y).ratio() for x in ta for y in tb), default=0.0)
        ia = {norm(x.get("ingredient_id")) for x in ra.get("ingredients", [])
              if isinstance(x, dict) and x.get("ingredient_id")}
        ib = {norm(x.get("ingredient_id")) for x in rb.get("ingredients", [])
              if isinstance(x, dict) and x.get("ingredient_id")}
        union = ia | ib
        ingredient_sim = len(ia & ib) / len(union) if union else 0.0
        if title_sim >= 0.86 or (title_sim >= 0.62 and ingredient_sim >= 0.80):
            reason = "similar_title" if title_sim >= 0.86 else "similar_title_and_ingredients"
            candidates[(a, b)] = (reason, round(title_sim, 3), round(ingredient_sim, 3))
        progress.update(done, f"matches found: {len(candidates):,}")

    result = []
    progress = TerminalProgress("Preparing duplicate report", max(1, len(candidates)))
    for done, ((a, b), (reason, title_sim, ingredient_sim)) in enumerate(sorted(candidates.items()), start=1):
        ra, rb = recipes[a], recipes[b]
        result.append({
            "recipe_a_index": a,
            "recipe_a_id": ra.get("id", ""),
            "recipe_a_title_ar": ra.get("title_ar", ""),
            "recipe_a_title_fr": ra.get("title_fr", ""),
            "recipe_b_index": b,
            "recipe_b_id": rb.get("id", ""),
            "recipe_b_title_ar": rb.get("title_ar", ""),
            "recipe_b_title_fr": rb.get("title_fr", ""),
            "match_type": reason,
            "title_similarity": title_sim,
            "ingredient_jaccard_similarity": ingredient_sim,
        })
        progress.update(done, f"duplicate candidates: {len(result):,}")
    return result


def main():
    parser = argparse.ArgumentParser(description="Read-only Ntaybo recipe data audit.")
    parser.add_argument("--recipes", default="kitchen-data-factory/data/recipes/sample_recipes.json")
    parser.add_argument("--ingredients", default="kitchen-data-factory/data/ingredients/tunisian_ingredients.json")
    parser.add_argument("--output", default="")
    args = parser.parse_args()

    recipes_path = Path(args.recipes)
    ingredients_path = Path(args.ingredients)
    if not recipes_path.exists():
        raise FileNotFoundError(f"Recipe file not found: {recipes_path.resolve()}")
    if not ingredients_path.exists():
        raise FileNotFoundError(f"Ingredient file not found: {ingredients_path.resolve()}")

    print("\\nNTAYBO RECIPE AUDITOR")
    print("Read-only audit. Original JSON files will not be changed.")
    print("Loading recipe and ingredient files...")
    recipes = load_json(recipes_path)
    ingredient_data = load_json(ingredients_path)
    if not isinstance(recipes, list):
        raise ValueError("Expected recipes JSON root to be a list.")
    if not isinstance(ingredient_data, list):
        raise ValueError("Expected ingredients JSON root to be a list.")

    ingredient_ids = {str(x.get("id")) for x in ingredient_data if isinstance(x, dict) and x.get("id")}
    duplicate_catalog_ids = [k for k, v in Counter(
        str(x.get("id")) for x in ingredient_data if isinstance(x, dict) and x.get("id")
    ).items() if v > 1]
    recipe_ids = [str(x.get("id")) for x in recipes if isinstance(x, dict) and x.get("id")]
    duplicate_recipe_ids = [k for k, v in Counter(recipe_ids).items() if v > 1]

    audits = []
    progress = TerminalProgress("Validating recipe completeness and ingredients", len(recipes))
    for i, recipe in enumerate(recipes, start=1):
        audits.append(recipe_quality(recipe, i - 1, {}, ingredient_ids))
        progress.update(i, f"recipe {i:,}")
    status_counts = Counter(x["status"] for x in audits)
    all_flags = Counter(flag.split(":")[0] for x in audits for flag in x["flags"])
    all_warnings = Counter(flag.split(":")[0] for x in audits for flag in x["warnings"])
    duplicates = build_duplicate_candidates(recipes)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path(args.output) if args.output else Path("kitchen-data-factory/data/audits") / timestamp
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"\\nWriting audit reports to: {output_dir.resolve()}")
    report_path = output_dir / "recipe_audit_report.csv"
    with report_path.open("w", newline="", encoding="utf-8-sig") as f:
        fields = ["index", "recipe_id", "title_ar", "title_fr", "status", "quality_score",
                  "ingredient_count", "valid_ingredient_count", "step_count",
                  "steps_with_ar", "steps_with_fr", "flags", "warnings"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in audits:
            out = dict(row)
            out["flags"] = " | ".join(row["flags"])
            out["warnings"] = " | ".join(row["warnings"])
            writer.writerow({k: out.get(k, "") for k in fields})

    duplicate_path = output_dir / "duplicate_candidates.csv"
    with duplicate_path.open("w", newline="", encoding="utf-8-sig") as f:
        fields = list(duplicates[0].keys()) if duplicates else [
            "recipe_a_index", "recipe_a_id", "recipe_a_title_ar", "recipe_a_title_fr",
            "recipe_b_index", "recipe_b_id", "recipe_b_title_ar", "recipe_b_title_fr",
            "match_type", "title_similarity", "ingredient_jaccard_similarity"
        ]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(duplicates)

    review_rows = [x for x in audits if x["status"] != "Ready"]
    review_path = output_dir / "recipes_needing_review.json"
    with review_path.open("w", encoding="utf-8") as f:
        json.dump(review_rows, f, ensure_ascii=False, indent=2)

    summary = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "read_only": True,
        "inputs": {
            "recipes_file": str(recipes_path.resolve()),
            "ingredients_file": str(ingredients_path.resolve()),
            "recipe_count": len(recipes),
            "ingredient_catalog_count": len(ingredient_data),
        },
        "recipe_status_counts": dict(status_counts),
        "quality_score_average": round(sum(x["quality_score"] for x in audits) / len(audits), 2) if audits else 0,
        "recipes_with_flags": sum(bool(x["flags"]) for x in audits),
        "recipes_with_warnings": sum(bool(x["warnings"]) for x in audits),
        "issue_counts": {
            "flags": dict(all_flags),
            "warnings": dict(all_warnings),
        },
        "ingredient_catalog": {
            "unique_ids": len(ingredient_ids),
            "duplicate_ids": duplicate_catalog_ids,
            "duplicate_id_count": len(duplicate_catalog_ids),
        },
        "recipe_ids": {
            "duplicate_ids": duplicate_recipe_ids,
            "duplicate_id_count": len(duplicate_recipe_ids),
        },
        "duplicate_candidates": len(duplicates),
        "duplicate_match_types": dict(Counter(x["match_type"] for x in duplicates)),
        "output_directory": str(output_dir.resolve()),
        "limitations": [
            "Automated checks identify structural and likely quality problems; they do not judge taste, food safety, or culinary correctness.",
            "Duplicate candidates are suggestions only. No recipes are merged or deleted.",
            "Missing Arabic/French translations are warnings, not automatic failures.",
            "Ingredient catalogue names and aliases are not semantically translated or merged by this audit."
        ],
    }
    summary_path = output_dir / "recipe_audit_summary.json"
    with summary_path.open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 66)
    print("NTAYBO RECIPE AUDIT COMPLETE — READ ONLY")
    print("=" * 66)
    print(f"Recipes checked:             {len(recipes):,}")
    print(f"Ingredient catalogue items:  {len(ingredient_data):,}")
    print(f"Ready:                       {status_counts.get('Ready', 0):,}")
    print(f"Needs review:                {status_counts.get('Needs review', 0):,}")
    print(f"Incomplete:                  {status_counts.get('Incomplete', 0):,}")
    print(f"Duplicate candidates:        {len(duplicates):,}")
    print(f"Duplicate recipe IDs:        {len(duplicate_recipe_ids):,}")
    print(f"Duplicate ingredient IDs:    {len(duplicate_catalog_ids):,}")
    print("\nReports:")
    print(f"  {report_path.resolve()}")
    print(f"  {summary_path.resolve()}")
    print(f"  {review_path.resolve()}")
    print(f"  {duplicate_path.resolve()}")
    print("\nOriginal JSON files were not modified.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\nAUDIT FAILED: {exc}", file=sys.stderr)
        sys.exit(1)
