from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .data_store import load_ingredients, load_recipes
from .matcher import match_recipes
from .parser import normalize_text, parse_ingredients_text

app = FastAPI(
    title="Cooking Assistant API",
    version="0.1.0",
    description="Tunisia-first Arabic/French Cooking Assistant API ($0 local stack).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ParseTextRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)


class MatchRecipesRequest(BaseModel):
    ingredient_ids: list[str] = Field(default_factory=list)
    excluded_allergens: list[str] = Field(default_factory=list)
    max_total_minutes: int | None = Field(default=None, ge=1)
    difficulty: str | None = Field(default=None, pattern="^(easy|medium|hard)$")
    max_missing: int = Field(default=2, ge=0, le=5)


@app.get("/")
def root():
    return {
        "service": "cooking-assistant-api",
        "status": "ok",
        "docs": "/docs",
        "health": "/api/v1/health",
    }


@app.get("/api/v1/health")
def health_check():
    return {"status": "ok", "service": "cooking-assistant-api"}


@app.get("/api/v1/ingredients")
def list_ingredients(
    q: str | None = Query(default=None, description="Search by Arabic, French, or Tunisian dialect alias"),
    category: str | None = Query(default=None),
):
    ingredients = load_ingredients()
    results = ingredients
    if category:
        results = [i for i in results if i.get("category") == category]
    if q:
        norm_q = normalize_text(q)
        filtered = []
        for ing in results:
            haystack = [ing["canonical_name"], ing["name_ar"], ing["name_fr"]] + ing.get("aliases", [])
            if any(norm_q in normalize_text(h) for h in haystack):
                filtered.append(ing)
        results = filtered
    return {"count": len(results), "items": results}


@app.get("/api/v1/ingredients/categories")
def list_ingredient_categories():
    ingredients = load_ingredients()
    categories = sorted({i["category"] for i in ingredients})
    return {"categories": categories}


@app.post("/api/v1/ingredients/parse-text")
def parse_text(payload: ParseTextRequest):
    ingredients = load_ingredients()
    candidates = parse_ingredients_text(payload.text, ingredients)
    return {
        "input_text": payload.text,
        "candidates": candidates,
        "requires_confirmation": True,
    }


@app.post("/api/v1/recipes/match")
def match(payload: MatchRecipesRequest):
    ingredients = load_ingredients()
    recipes = load_recipes()
    return match_recipes(
        confirmed_ingredient_ids=payload.ingredient_ids,
        ingredients=ingredients,
        recipes=recipes,
        excluded_allergens=payload.excluded_allergens,
        max_total_minutes=payload.max_total_minutes,
        difficulty=payload.difficulty,
        max_missing=payload.max_missing,
    )


@app.get("/api/v1/recipes")
def list_recipes(
    category: str | None = Query(default=None),
    exclude_allergens: str | None = Query(default=None, description="Comma-separated allergen ids"),
):
    recipes = load_recipes()
    if category:
        recipes = [r for r in recipes if category in r.get("categories", [])]
    excluded = {a.strip().lower() for a in (exclude_allergens or "").split(",") if a.strip()}
    if excluded:
        by_id = {i["id"]: i for i in load_ingredients()}
        recipes = [
            r
            for r in recipes
            if not any(
                a.lower() in excluded
                for item in r["ingredients"]
                for a in by_id.get(item["ingredient_id"], {}).get("allergens", [])
            )
        ]
    return {"count": len(recipes), "items": recipes}


@app.get("/api/v1/recipes/{recipe_id}")
def get_recipe(recipe_id: str):
    recipes = load_recipes()
    for recipe in recipes:
        if recipe["id"] == recipe_id or recipe["slug"] == recipe_id:
            by_id = {i["id"]: i for i in load_ingredients()}
            # Includes optional ingredients, same rule as the matcher's exclusion.
            allergens = sorted(
                {
                    a.lower()
                    for item in recipe["ingredients"]
                    for a in by_id.get(item["ingredient_id"], {}).get("allergens", [])
                }
            )
            return {**recipe, "allergens": allergens}
    raise HTTPException(status_code=404, detail="Recipe not found")


@app.get("/api/v1/categories")
def list_categories():
    recipes = load_recipes()
    cats = sorted({c for r in recipes for c in r.get("categories", [])})
    return {"categories": cats}
