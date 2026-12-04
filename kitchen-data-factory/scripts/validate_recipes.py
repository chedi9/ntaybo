import json
import sys
from pathlib import Path


def validate(ingredients_path: Path, recipes_path: Path) -> int:
    ingredients = json.loads(ingredients_path.read_text(encoding="utf-8"))
    recipes = json.loads(recipes_path.read_text(encoding="utf-8"))

    valid_ing_ids = {item["id"] for item in ingredients}
    seen_recipe_ids = set()
    seen_slugs = set()
    errors = []

    for recipe in recipes:
        rid = recipe.get("id")
        slug = recipe.get("slug")
        if not rid or not slug:
            errors.append(f"Recipe missing id or slug: {recipe}")
            continue
        if rid in seen_recipe_ids:
            errors.append(f"Duplicate recipe id: {rid}")
        if slug in seen_slugs:
            errors.append(f"Duplicate recipe slug: {slug}")
        seen_recipe_ids.add(rid)
        seen_slugs.add(slug)

        for field in ("title_ar", "title_fr", "description_ar", "description_fr", "difficulty", "source_name", "review_status"):
            if not recipe.get(field):
                errors.append(f"Recipe {rid} missing required field: {field}")

        if not recipe.get("ingredients"):
            errors.append(f"Recipe {rid} has no ingredients")
        for ing in recipe.get("ingredients", []):
            if ing["ingredient_id"] not in valid_ing_ids:
                errors.append(f"Recipe {rid} references unknown ingredient_id: {ing['ingredient_id']}")

        steps = recipe.get("steps", [])
        if not steps:
            errors.append(f"Recipe {rid} has no steps")
        expected_nums = list(range(1, len(steps) + 1))
        actual_nums = [s.get("step_number") for s in steps]
        if actual_nums != expected_nums:
            errors.append(f"Recipe {rid} has non-sequential step numbers: {actual_nums}")

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print(f"OK: Validated {len(ingredients)} ingredients and {len(recipes)} recipes with 0 errors.")
    return 0


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    sys.exit(
        validate(
            root / "data" / "ingredients" / "tunisian_ingredients.json",
            root / "data" / "recipes" / "sample_recipes.json",
        )
    )
