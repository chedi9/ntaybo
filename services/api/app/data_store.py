import json
import os
from pathlib import Path
from typing import Any


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def load_ingredients() -> list[dict[str, Any]]:
    rel = os.getenv(
        "INGREDIENTS_PATH",
        "kitchen-data-factory/data/ingredients/tunisian_ingredients_expanded.json",
    )
    path = Path(rel) if Path(rel).is_absolute() else _repo_root() / rel
    return json.loads(path.read_text(encoding="utf-8"))


def load_recipes() -> list[dict[str, Any]]:
    rel = os.getenv(
        "RECIPES_PATH",
        "kitchen-data-factory/data/recipes/sample_recipes.json",
    )
    path = Path(rel) if Path(rel).is_absolute() else _repo_root() / rel
    recipes = json.loads(path.read_text(encoding="utf-8"))
    approved = [r for r in recipes if r.get("review_status") == "approved"]

    return approved
