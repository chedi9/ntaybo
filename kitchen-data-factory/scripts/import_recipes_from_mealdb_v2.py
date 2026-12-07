"""Import world recipes with ingredients and steps from TheMealDB (free, $0 API).

Usage:
    python kitchen-data-factory/scripts/import_recipes_from_mealdb.py --letters a,b,c --approve
    python kitchen-data-factory/scripts/import_recipes_from_mealdb.py --all --approve
"""

from __future__ import annotations

import argparse
import json
import re
import string
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
INGREDIENTS_PATH = ROOT / "kitchen-data-factory" / "data" / "ingredients" / "tunisian_ingredients.json"
RECIPES_PATH = ROOT / "kitchen-data-factory" / "data" / "recipes" / "sample_recipes.json"


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "item"


def ing_id_from_name(name: str) -> str:
    return "ing_" + re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def parse_measure(measure: str) -> tuple[float | None, str | None]:
    m = (measure or "").strip()
    if not m:
        return None, None
    m = m.replace("½", "1/2").replace("¼", "1/4").replace("¾", "3/4")
    fraction = re.match(r"^(\d+)\s+(\d+)\s*/\s*(\d+)\s*(.*)$", m)
    if fraction:
        whole, numerator, denominator, unit = fraction.groups()
        if int(denominator) == 0:
            return None, m
        return float(whole) + float(numerator) / float(denominator), unit.strip() or "unit"
    fraction = re.match(r"^(\d+)\s*/\s*(\d+)\s*(.*)$", m)
    if fraction:
        numerator, denominator, unit = fraction.groups()
        if int(denominator) == 0:
            return None, m
        return float(numerator) / float(denominator), unit.strip() or "unit"
    match = re.match(r"^(\d+(?:\.\d+)?)\s*(.*)$", m)
    if match:
        return float(match.group(1)), match.group(2).strip() or "unit"
    # Qualitative measures (e.g. “to taste”, “for frying”) are units, not quantities.
    return None, m


def split_steps(instructions: str) -> list[dict[str, Any]]:
    raw_lines = [
        line.strip()
        for line in re.split(r"\r?\n+|(?<=[.!?])\s+(?=[A-Z])", instructions or "")
        if line.strip()
    ]
    steps: list[dict[str, Any]] = []
    for idx, line in enumerate(raw_lines, start=1):
        steps.append(
            {
                "step_number": idx,
                "instruction_ar": line,
                "instruction_fr": line,
                "duration_minutes": None,
            }
        )
    return [step for step in steps if not re.fullmatch(r"(?:step|instruction|direction|method|preparation)\s*\d*", re.sub(r"[^a-z0-9 ]+", " ", step["instruction_ar"].lower()).strip())]


def fetch_meals_by_letter(letter: str) -> list[dict[str, Any]]:
    url = f"https://www.themealdb.com/api/json/v1/1/search.php?f={letter}"
    with urllib.request.urlopen(url, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("meals") or []


def main() -> None:
    parser = argparse.ArgumentParser(description="Import world recipes from TheMealDB.")
    parser.add_argument("--letters", default="a,b", help="Comma-separated letters (a-z).")
    parser.add_argument("--all", action="store_true", help="Fetch all letters a-z.")
    parser.add_argument("--write", action="store_true", help="Write changes to the JSON files. Without this flag, the importer runs in dry-run mode.")
    args = parser.parse_args()

    letters = list(string.ascii_lowercase) if args.all else [
        c.strip().lower() for c in args.letters.split(",") if c.strip()
    ]

    ingredients: list[dict[str, Any]] = json.loads(INGREDIENTS_PATH.read_text(encoding="utf-8"))
    recipes: list[dict[str, Any]] = json.loads(RECIPES_PATH.read_text(encoding="utf-8"))

    ing_by_id = {i["id"]: i for i in ingredients}
    ing_by_name = {i["canonical_name"].lower(): i["id"] for i in ingredients}
    existing_recipe_ids = {r["id"] for r in recipes}

    added_recipes = 0
    added_ingredients = 0
    skipped_no_steps = 0

    total_letters = len(letters)
    for letter_index, letter in enumerate(letters, 1):
        width = 24
        filled = int(width * (letter_index - 1) / max(total_letters, 1))
        print(f"\r[FETCH] [{'#' * filled}{'.' * (width - filled)}] {letter_index - 1}/{total_letters} letters | next: {letter}", end="", flush=True)
        for meal in fetch_meals_by_letter(letter):
            rec_id = f"rec_mealdb_{meal['idMeal']}"
            if rec_id in existing_recipe_ids:
                continue

            rec_ingredients: list[dict[str, Any]] = []
            seen_ing_ids: set[str] = set()

            for idx in range(1, 21):
                raw_name = (meal.get(f"strIngredient{idx}") or "").strip()
                if not raw_name:
                    continue
                raw_measure = meal.get(f"strMeasure{idx}") or ""
                norm_name = raw_name.lower()

                ing_id = ing_by_name.get(norm_name) or ing_id_from_name(raw_name)
                if ing_id not in ing_by_id:
                    new_ing = {
                        "id": ing_id,
                        "canonical_name": norm_name.replace(" ", "_"),
                        "name_ar": raw_name,
                        "name_fr": raw_name,
                        "category": "world_pantry",
                        "default_unit": "unit",
                        "is_pantry_staple": False,
                        "allergens": [],
                        "aliases": [norm_name],
                    }
                    ingredients.append(new_ing)
                    ing_by_id[ing_id] = new_ing
                    ing_by_name[norm_name] = ing_id
                    added_ingredients += 1

                # Preserve repeated source rows: the same ingredient can be used in separate stages.
                qty, unit = parse_measure(raw_measure)
                rec_ingredients.append(
                    {
                        "ingredient_id": ing_id,
                        "quantity": qty,
                        "unit": unit,
                        "is_optional": False,
                    }
                )

            if not rec_ingredients:
                continue

            title = (meal.get("strMeal") or "Recipe").strip()
            area = (meal.get("strArea") or "International").strip()
            category = slugify(meal.get("strCategory") or "world")
            steps = split_steps(meal.get("strInstructions") or "")
            if not steps:
                skipped_no_steps += 1
                continue
            videos = []
            if meal.get("strYoutube"):
                videos.append({"title": title, "url": meal["strYoutube"]})

            recipes.append(
                {
                    "id": rec_id,
                    "slug": slugify(f"{title}-{meal['idMeal']}"),
                    "title_ar": title,
                    "title_fr": title,
                    "description_ar": f"{area} recipe: {title}.",
                    "description_fr": f"Recette ({area}) : {title}.",
                    "cuisine": area,
                    "categories": [category, slugify(area)],
                    "difficulty": "medium" if len(steps) > 5 else "easy",
                    "prep_minutes": None,
                    "cook_minutes": None,
                    "default_servings": None,
                    "estimated_cost_tnd": None,
                    "cost_note": "Imported from TheMealDB.",
                    "diet_tags": [],
                    "source_name": "TheMealDB",
                    "source_url": meal.get("strSource") or f"https://www.themealdb.com/meal/{meal['idMeal']}",
                    "review_status": "source_imported_review",
                    "ingredients": rec_ingredients,
                    "steps": steps,
                    "videos": videos,
                }
            )
            existing_recipe_ids.add(rec_id)
            added_recipes += 1

    print(f"\r[FETCH] [{'#' * 24}] {total_letters}/{total_letters} letters | complete".ljust(100))
    print("\nIMPORT SUMMARY")
    print(f"  Recipes prepared: {added_recipes:,}")
    print(f"  New ingredients prepared: {added_ingredients:,}")
    print(f"  Skipped (no usable instructions): {skipped_no_steps:,}")
    if args.write:
        from datetime import datetime
        import shutil
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = RECIPES_PATH.parent.parent / "backups" / "themealdb_standalone" / stamp
        backup_dir.mkdir(parents=True, exist_ok=True)
        for source in (RECIPES_PATH, INGREDIENTS_PATH):
            if source.exists():
                shutil.copy2(source, backup_dir / source.name)
        INGREDIENTS_PATH.write_text(json.dumps(ingredients, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        RECIPES_PATH.write_text(json.dumps(recipes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\nFiles written. Backup: {backup_dir}")
    else:
        print("\nDRY-RUN ONLY: no files were modified. Re-run with --write to apply after reviewing.")


if __name__ == "__main__":
    main()
