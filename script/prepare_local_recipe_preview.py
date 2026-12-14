#!/usr/bin/env python3
"""Create a local-only 2,000 recipe preview from already downloaded public-domain methods."""
from __future__ import annotations

import json
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "kitchen-data-factory/data/imports/open_recipe_archive_v4/archive_recipes_staging_v4.json"
OUTPUT = ROOT / "kitchen-data-factory/data/imports/local_recipe_preview_2000.json"
TARGET = 2000
LOCAL_D1 = ROOT / "apps/web/.wrangler/state/v3/d1/miniflare-D1DatabaseObject/bb6f63160c055626a23f3c620b4f05fdedf56a1abe39c339b49c72bed6146cb6.sqlite"

# Give the preview a broad spread, with several Asian recipe collections up front.
COLLECTION_ORDER = [
    "chinese-kitchen", "japanese-kitchen", "indian-kitchen", "filipino-kitchen",
    "cozinha-brasileira", "cucina-italiana", "cocina-mexicana", "ottoman-turkish",
    "cocina-chilena", "cocina-argentina", "cocina-guatemalteca", "cocina-espanola",
    "cozinha-portuguesa", "australian-table", "canadian-kitchen", "louisiana-creole",
    "west-indies",
]
COLLECTION_QUOTAS = {
    "chinese-kitchen": 91,
    "japanese-kitchen": 83,
    "indian-kitchen": 350,
    "filipino-kitchen": 123,
    "cozinha-brasileira": 300,
    "cucina-italiana": 200,
    "cocina-mexicana": 601,
    "ottoman-turkish": 193,
}


def eligible(row: dict[str, Any]) -> bool:
    metadata = row.get("raw_metadata") or {}
    return (
        metadata.get("license") == "public-domain"
        and len(row.get("ingredients") or []) >= 3
        and len(row.get("steps") or []) >= 2
        and not row.get("duplicate_candidate")
        and bool(row.get("title_original"))
    )


def to_preview(row: dict[str, Any]) -> dict[str, Any]:
    raw = row.get("raw_metadata") or {}
    ingredients = [
        str(item.get("original_text", "")).strip()
        for item in (row.get("ingredients") or [])
        if isinstance(item, dict) and str(item.get("original_text", "")).strip()
    ]
    steps = [
        {"step_number": int(item.get("step_number") or index + 1),
         "instruction_original": str(item.get("instruction_original", "")).strip()}
        for index, item in enumerate(row.get("steps") or [])
        if isinstance(item, dict) and str(item.get("instruction_original", "")).strip()
    ]
    return {
        "id": row["id"],
        "original_title": row["title_original"],
        "title_fr": None,
        "title_ar": None,
        "description_fr": None,
        "description_ar": None,
        "translation_status": "pending",
        "source_name": row.get("source_name") or "Open Recipe Archive",
        "source_url": raw.get("source_url") or row.get("source_url"),
        "source_license": "public-domain",
        "original_language": "en",
        "mapped_ingredient_count": sum(bool(i.get("ingredient_id")) for i in row.get("ingredients", []) if isinstance(i, dict)),
        "ingredients": ingredients,
        "steps": steps,
        "metadata": {
            "preview_only": True,
            "historical": True,
            "collection": row.get("source_collection"),
            "collection_name": raw.get("collection_name"),
            "author": raw.get("author"),
            "source_title": raw.get("source_title"),
            "source_year": raw.get("source_year"),
            "license": "public-domain",
        },
    }


def load_local_tunisian() -> list[dict[str, Any]]:
    if not LOCAL_D1.exists():
        raise SystemExit(f"Local D1 snapshot not found: {LOCAL_D1}")
    connection = sqlite3.connect(f"file:{LOCAL_D1}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    recipes = connection.execute(
        "SELECT * FROM recipes WHERE review_status='approved' AND lower(cuisine)='tunisian' "
        "ORDER BY title_fr COLLATE NOCASE"
    ).fetchall()
    output = []
    for recipe in recipes:
        steps = connection.execute(
            "SELECT step_number,instruction_fr,instruction_ar,duration_minutes FROM recipe_steps "
            "WHERE recipe_id=? ORDER BY step_number", (recipe["id"],)
        ).fetchall()
        ingredients = connection.execute(
            "SELECT ri.quantity,ri.unit,ri.preparation_note,ri.is_optional,i.name_fr,i.name_ar "
            "FROM recipe_ingredients ri JOIN ingredients i ON i.id=ri.ingredient_id "
            "WHERE ri.recipe_id=? ORDER BY ri.sort_order", (recipe["id"],)
        ).fetchall()
        output.append({
            "id": recipe["id"], "original_title": recipe["title_fr"],
            "title_fr": recipe["title_fr"], "title_ar": recipe["title_ar"],
            "description_fr": recipe["description_fr"], "description_ar": recipe["description_ar"],
            "translation_status": "reviewed", "source_name": "Ntaybo reviewed Tunisian recipes",
            "source_url": recipe["source_url"], "source_license": "Ntaybo project content",
            "original_language": "fr", "mapped_ingredient_count": len(ingredients),
            "ingredients": [f"{i['quantity'] or ''} {i['unit'] or ''} {i['name_fr']}".strip() for i in ingredients],
            "ingredients_fr": [f"{i['quantity'] or ''} {i['unit'] or ''} {i['name_fr']}".strip() for i in ingredients],
            "ingredients_ar": [f"{i['quantity'] or ''} {i['unit'] or ''} {i['name_ar']}".strip() for i in ingredients],
            "steps": [{"step_number": s["step_number"], "instruction_original": s["instruction_fr"]} for s in steps],
            "steps_fr": [{"step_number": s["step_number"], "instruction_original": s["instruction_fr"]} for s in steps],
            "steps_ar": [{"step_number": s["step_number"], "instruction_original": s["instruction_ar"]} for s in steps],
            "metadata": {"preview_only": True, "cuisine": recipe["cuisine"], "course": None,
                         "total_minutes": (recipe["prep_minutes"] or 0) + (recipe["cook_minutes"] or 0),
                         "servings": recipe["default_servings"], "reviewed": True},
        })
    connection.close()
    if len(output) != 59:
        raise SystemExit(f"Expected the local snapshot's 59 approved Tunisian recipes; found {len(output)}")
    return output


def main() -> None:
    if not SOURCE.exists():
        raise SystemExit(f"Local full-method archive not found: {SOURCE}")
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))
    candidates = [row for row in rows if eligible(row)]
    by_collection: dict[str, list[dict[str, Any]]] = {}
    for row in candidates:
        by_collection.setdefault(row.get("source_collection") or "", []).append(row)
    for values in by_collection.values():
        values.sort(key=lambda r: (r.get("title_normalized") or r.get("title_original") or "", r["id"]))

    chosen: list[dict[str, Any]] = []
    selected_ids: set[str] = set()
    archive_target = TARGET - 59
    for collection in COLLECTION_ORDER:
        quota = COLLECTION_QUOTAS.get(collection, 0)
        selected = by_collection.get(collection, [])[:quota]
        chosen.extend(selected)
        selected_ids.update(row["id"] for row in selected)
    # Fill any remainder from other eligible source collections, preserving a stable result.
    if len(chosen) < archive_target:
        for row in sorted(candidates, key=lambda r: (r.get("source_collection") or "", r.get("title_normalized") or "", r["id"])):
            if row["id"] in selected_ids:
                continue
            chosen.append(row)
            if len(chosen) == archive_target:
                break
    if len(chosen) != archive_target:
        raise SystemExit(f"Need {archive_target} complete public-domain recipes; found {len(chosen)}")

    tunisian = load_local_tunisian()
    preview = tunisian + [to_preview(row) for row in chosen]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(preview, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    counts = Counter(row.get("source_collection") or "unknown" for row in chosen)
    print(json.dumps({
        "preview_only": True,
        "rows": len(preview),
        "with_methods": sum(bool(row["steps"]) for row in preview),
        "approved_tunisian": len(tunisian),
        "historical_public_domain": len(chosen),
        "collections": dict(counts.most_common()),
        "output": str(OUTPUT.relative_to(ROOT)),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
