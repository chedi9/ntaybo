from typing import Any


def match_recipes(
    confirmed_ingredient_ids: list[str],
    ingredients: list[dict[str, Any]],
    recipes: list[dict[str, Any]],
    excluded_allergens: list[str] | None = None,
    max_total_minutes: int | None = None,
    difficulty: str | None = None,
    max_missing: int = 2,
) -> dict[str, Any]:
    available = set(confirmed_ingredient_ids)
    excluded = {a.lower() for a in (excluded_allergens or [])}
    ing_map = {item["id"]: item for item in ingredients}

    you_can_cook_now: list[dict[str, Any]] = []
    almost_ready: list[dict[str, Any]] = []

    for recipe in recipes:
        total_minutes = recipe["prep_minutes"] + recipe["cook_minutes"]
        if max_total_minutes is not None and total_minutes > max_total_minutes:
            continue
        if difficulty is not None and recipe["difficulty"] != difficulty:
            continue

        # Collect structured allergens from all recipe ingredients
        recipe_allergens: set[str] = set()
        for item in recipe["ingredients"]:
            ing_obj = ing_map.get(item["ingredient_id"], {})
            for allergen in ing_obj.get("allergens", []):
                recipe_allergens.add(allergen.lower())

        # Strict allergy exclusion BEFORE ranking
        if excluded & recipe_allergens:
            continue

        required = [i for i in recipe["ingredients"] if not i.get("is_optional", False)]
        if not required:
            continue

        missing = [
            {
                "ingredient_id": item["ingredient_id"],
                "name_ar": ing_map.get(item["ingredient_id"], {}).get("name_ar", item["ingredient_id"]),
                "name_fr": ing_map.get(item["ingredient_id"], {}).get("name_fr", item["ingredient_id"]),
            }
            for item in required
            if item["ingredient_id"] not in available
        ]

        matched_count = len(required) - len(missing)
        coverage = round(matched_count / len(required), 2)

        if matched_count == 0 and len(missing) > max_missing:
            continue

        entry = {
            "recipe_id": recipe["id"],
            "slug": recipe["slug"],
            "title_ar": recipe["title_ar"],
            "title_fr": recipe["title_fr"],
            "difficulty": recipe["difficulty"],
            "prep_minutes": recipe["prep_minutes"],
            "cook_minutes": recipe["cook_minutes"],
            "total_minutes": total_minutes,
            "default_servings": recipe["default_servings"],
            "estimated_cost_tnd": recipe.get("estimated_cost_tnd"),
            "allergens": sorted(recipe_allergens),
            "coverage": coverage,
            "missing_ingredients": missing,
            "explanation": (
                "You have all required ingredients."
                if not missing
                else f"Missing {len(missing)} required ingredient(s)."
            ),
        }

        if not missing:
            you_can_cook_now.append(entry)
        elif len(missing) <= max_missing:
            almost_ready.append(entry)

    you_can_cook_now.sort(key=lambda r: (r["total_minutes"], r["recipe_id"]))
    almost_ready.sort(key=lambda r: (len(r["missing_ingredients"]), -r["coverage"], r["total_minutes"]))

    return {
        "you_can_cook_now": you_can_cook_now,
        "almost_ready": almost_ready,
    }
