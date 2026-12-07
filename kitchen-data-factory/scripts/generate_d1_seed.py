"""Generate D1-compatible SQLite seed SQL from approved JSON datasets."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INGREDIENTS_PATH = ROOT / "kitchen-data-factory" / "data" / "ingredients" / "tunisian_ingredients.json"
RECIPES_PATH = ROOT / "kitchen-data-factory" / "data" / "recipes" / "sample_recipes.json"
OUTPUT_PATH = ROOT / "apps" / "web" / "migrations" / "0002_seed_approved_data.sql"


def normalize_text(text: str) -> str:
    text = text.strip().lower()
    nfkd = unicodedata.normalize("NFKD", text)
    no_accents = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    no_accents = (
        no_accents.replace("أ", "ا")
        .replace("إ", "ا")
        .replace("آ", "ا")
        .replace("ة", "ه")
        .replace("ى", "ي")
    )
    no_accents = re.sub(r"[^\w\s]", " ", no_accents)
    return re.sub(r"\s+", " ", no_accents).strip()


def sql_str(value: str | None) -> str:
    if value is None:
        return "NULL"
    return "'" + value.replace("'", "''") + "'"


def sql_num(value: int | float | None) -> str:
    if value is None:
        return "NULL"
    return str(value)


def detect_language(alias: str) -> str:
    if any("\u0600" <= ch <= "\u06FF" for ch in alias):
        return "ar"
    return "fr"


def main() -> None:
    ingredients = json.loads(INGREDIENTS_PATH.read_text(encoding="utf-8"))
    recipes = json.loads(RECIPES_PATH.read_text(encoding="utf-8"))
    approved_recipes = [r for r in recipes if r.get("review_status") == "approved"]

    lines: list[str] = [
        "-- Ntaybo — Approved Seed Data for Cloudflare D1 (SQLite)",
        "-- Generated from kitchen-data-factory/data/ingredients/tunisian_ingredients.json",
        "-- and kitchen-data-factory/data/recipes/sample_recipes.json",
        "",
    ]

    seen_allergens: set[str] = set()
    for ing in ingredients:
        lines.append(
            "INSERT OR IGNORE INTO ingredients "
            "(id, canonical_name, name_ar, name_fr, category, default_unit, is_pantry_staple) VALUES ("
            f"{sql_str(ing['id'])}, {sql_str(ing['canonical_name'])}, {sql_str(ing['name_ar'])}, "
            f"{sql_str(ing['name_fr'])}, {sql_str(ing['category'])}, {sql_str(ing['default_unit'])}, "
            f"{1 if ing.get('is_pantry_staple') else 0});"
        )

        for alias in ing.get("aliases", []):
            norm = normalize_text(alias)
            if not norm:
                continue
            lang = detect_language(alias)
            lines.append(
                "INSERT OR IGNORE INTO ingredient_aliases "
                "(ingredient_id, alias, language, normalized_alias) VALUES ("
                f"{sql_str(ing['id'])}, {sql_str(alias)}, {sql_str(lang)}, {sql_str(norm)});"
            )

        for allergen in ing.get("allergens", []):
            if allergen not in seen_allergens:
                seen_allergens.add(allergen)
                lines.append(
                    "INSERT OR IGNORE INTO allergens (id, canonical_code, name_ar, name_fr) VALUES ("
                    f"{sql_str(allergen)}, {sql_str(allergen)}, {sql_str(allergen)}, {sql_str(allergen)});"
                )
            lines.append(
                "INSERT OR IGNORE INTO ingredient_allergens (ingredient_id, allergen_id) VALUES ("
                f"{sql_str(ing['id'])}, {sql_str(allergen)});"
            )

    lines.append("")
    seen_categories: set[str] = set()

    for rec in approved_recipes:
        lines.append(
            "INSERT OR IGNORE INTO recipes "
            "(id, slug, title_ar, title_fr, description_ar, description_fr, cuisine, difficulty, "
            "prep_minutes, cook_minutes, default_servings, estimated_cost_tnd, cost_note, source_name, review_status) VALUES ("
            f"{sql_str(rec['id'])}, {sql_str(rec['slug'])}, {sql_str(rec['title_ar'])}, {sql_str(rec['title_fr'])}, "
            f"{sql_str(rec['description_ar'])}, {sql_str(rec['description_fr'])}, {sql_str(rec['cuisine'])}, "
            f"{sql_str(rec['difficulty'])}, {sql_num(rec['prep_minutes'])}, {sql_num(rec['cook_minutes'])}, "
            f"{sql_num(rec['default_servings'])}, {sql_num(rec.get('estimated_cost_tnd'))}, "
            f"{sql_str(rec.get('cost_note'))}, {sql_str(rec['source_name'])}, {sql_str(rec['review_status'])});"
        )

        for cat in rec.get("categories", []):
            if cat not in seen_categories:
                seen_categories.add(cat)
                lines.append(
                    "INSERT OR IGNORE INTO recipe_categories (id, slug, name_ar, name_fr) VALUES ("
                    f"{sql_str(cat)}, {sql_str(cat)}, {sql_str(cat)}, {sql_str(cat)});"
                )
            lines.append(
                "INSERT OR IGNORE INTO recipe_category_links (recipe_id, category_id) VALUES ("
                f"{sql_str(rec['id'])}, {sql_str(cat)});"
            )

        for tag in rec.get("diet_tags", []):
            lines.append(
                "INSERT OR IGNORE INTO recipe_diet_tags (recipe_id, tag, verification_status) VALUES ("
                f"{sql_str(rec['id'])}, {sql_str(tag)}, 'verified');"
            )

        for idx, item in enumerate(rec.get("ingredients", []), start=1):
            lines.append(
                "INSERT OR IGNORE INTO recipe_ingredients "
                "(recipe_id, ingredient_id, quantity, unit, is_optional, sort_order) VALUES ("
                f"{sql_str(rec['id'])}, {sql_str(item['ingredient_id'])}, {sql_num(item.get('quantity'))}, "
                f"{sql_str(item.get('unit'))}, {1 if item.get('is_optional') else 0}, {idx});"
            )

        for step in rec.get("steps", []):
            lines.append(
                "INSERT OR IGNORE INTO recipe_steps "
                "(recipe_id, step_number, instruction_ar, instruction_fr, duration_minutes) VALUES ("
                f"{sql_str(rec['id'])}, {sql_num(step['step_number'])}, {sql_str(step['instruction_ar'])}, "
                f"{sql_str(step['instruction_fr'])}, {sql_num(step.get('duration_minutes'))});"
            )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Generated {OUTPUT_PATH.relative_to(ROOT)} ({len(ingredients)} ingredients, {len(approved_recipes)} approved recipes).")


if __name__ == "__main__":
    main()
