#!/usr/bin/env python3
"""Prepare private, idempotent D1 SQL batches from merged archive translations.

This only writes SQL files and a manifest. It never invokes Wrangler or writes
to a database. Records are staged as private/unverified/pending review.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Iterator

CHUNK_SIZE = 1024 * 1024
COLUMNS = (
    "id, original_title, source_name, source_url, source_license, original_language, "
    "mapped_ingredient_count, ingredients_json, steps_json, metadata_json, review_status, "
    "import_status, visibility_status, title_fr, title_ar, description_original, notes_original, "
    "description_fr, description_ar, notes_fr, notes_ar, ingredients_fr_json, ingredients_ar_json, "
    "steps_fr_json, steps_ar_json, translation_status, translation_provider, translation_model, "
    "translation_recorded_at, translation_languages_json, translation_provenance_json, translation_reviewed_at"
)
UPDATE_COLUMNS = (
    "title_fr, title_ar, description_original, notes_original, description_fr, description_ar, "
    "notes_fr, notes_ar, ingredients_fr_json, ingredients_ar_json, steps_fr_json, steps_ar_json, "
    "translation_status, translation_provider, translation_model, "
    "translation_recorded_at, translation_languages_json, translation_provenance_json, translation_reviewed_at"
)


def iter_json_array(path: Path) -> Iterator[dict[str, Any]]:
    """Read a top-level JSON array incrementally to avoid loading the archive at once."""
    decoder = json.JSONDecoder()
    with path.open(encoding="utf-8") as source:
        buffer = source.read(CHUNK_SIZE)
        position = 0
        eof = not bool(buffer)

        def refill() -> None:
            nonlocal buffer, position, eof
            buffer = buffer[position:]
            position = 0
            chunk = source.read(CHUNK_SIZE)
            if chunk:
                buffer += chunk
            else:
                eof = True

        def available() -> bool:
            nonlocal eof
            while position >= len(buffer) and not eof:
                refill()
            return position < len(buffer)

        def skip_space() -> None:
            nonlocal position
            while True:
                while position < len(buffer) and buffer[position].isspace():
                    position += 1
                if position < len(buffer) or eof:
                    return
                refill()

        skip_space()
        if not available() or buffer[position] != "[":
            raise ValueError(f"Expected a top-level JSON array in {path}")
        position += 1
        expect_value = True
        first = True

        while True:
            skip_space()
            if not available():
                raise ValueError(f"Unexpected end of JSON array in {path}")
            char = buffer[position]
            if expect_value:
                if char == "]":
                    if not first:
                        raise ValueError(f"Trailing comma in JSON array in {path}")
                    position += 1
                    if buffer[position:].strip() or source.read().strip():
                        raise ValueError(f"Unexpected data after JSON array in {path}")
                    return
                while True:
                    try:
                        row, end = decoder.raw_decode(buffer, position)
                        break
                    except json.JSONDecodeError:
                        if eof:
                            raise
                        refill()
                if not isinstance(row, dict):
                    raise ValueError("Every merged archive record must be a JSON object")
                position = end
                first = False
                expect_value = False
                yield row
            else:
                if char == ",":
                    position += 1
                    expect_value = True
                elif char == "]":
                    position += 1
                    if buffer[position:].strip() or source.read().strip():
                        raise ValueError(f"Unexpected data after JSON array in {path}")
                    return
                else:
                    raise ValueError(f"Expected comma or closing bracket in {path}")


def sql_literal(value: Any) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def recipe_values(recipe: dict[str, Any]) -> list[Any]:
    languages = recipe.get("translation_languages") or []
    if "fr" not in languages:
        raise ValueError(f"{recipe.get('id')}: merged record has no French translation")
    if not recipe.get("title_fr"):
        raise ValueError(f"{recipe.get('id')}: French title is missing")

    metadata_fields = (
        "title_normalized", "source_collection", "source_path", "prep_minutes", "cook_minutes",
        "default_servings", "mapped_ingredients", "unmatched_ingredients", "duplicate_candidate",
        "review_bucket", "quality_flags", "safety_review_flags", "safety_evidence",
        "raw_metadata", "extraction_method",
    )
    metadata = {key: recipe.get(key) for key in metadata_fields if key in recipe}
    ingredients = recipe.get("ingredients") or []
    steps = recipe.get("steps") or []
    mapped = recipe.get("mapped_ingredients")
    mapped_count = int(mapped) if isinstance(mapped, (int, float)) else len(mapped or [])
    if not isinstance(ingredients, list) or not isinstance(steps, list):
        raise ValueError(f"{recipe.get('id')}: ingredients/steps must be arrays")

    return [
        recipe["id"], recipe.get("title_original") or "", recipe.get("source_name") or "Open Recipe Archive",
        recipe.get("source_url"), "unverified", recipe.get("original_language") or "en",
        mapped_count, json_text(ingredients), json_text(steps), json_text(metadata),
        "pending_review", "staging_only", "private", recipe.get("title_fr"), recipe.get("title_ar"),
        recipe.get("description_original"), recipe.get("notes_original"), recipe.get("description_fr"),
        recipe.get("description_ar"), recipe.get("notes_fr"), recipe.get("notes_ar"),
        recipe.get("ingredients_fr_json"), recipe.get("ingredients_ar_json"),
        recipe.get("steps_fr_json"), recipe.get("steps_ar_json"),
        recipe.get("translation_status") or "translated_unreviewed", recipe.get("translation_provider"),
        recipe.get("translation_model"), recipe.get("translation_recorded_at"),
        recipe.get("translation_languages_json") or json_text(languages),
        recipe.get("translation_provenance_json") or json_text(recipe.get("translation_provenance") or {}),
        recipe.get("translation_reviewed_at"),
    ]


def insert_sql(values: list[Any]) -> str:
    placeholders = ", ".join(sql_literal(value) for value in values)
    updates = ", ".join(f"{column} = excluded.{column}" for column in UPDATE_COLUMNS.split(", "))
    return (
        f"INSERT INTO archive_recipes ({COLUMNS}) VALUES ({placeholders}) "
        "ON CONFLICT(id) DO UPDATE SET " + updates + " "
        "WHERE archive_recipes.import_status = 'staging_only' "
        "AND archive_recipes.visibility_status = 'private' "
        "AND archive_recipes.review_status = 'pending_review';"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Merged translated archive JSON array")
    parser.add_argument("--output-dir", type=Path, required=True, help="New or empty directory for SQL batches")
    parser.add_argument("--batch-size", type=int, default=100, help="Records per SQL file")
    args = parser.parse_args()
    if args.batch_size < 1 or args.batch_size > 500:
        raise SystemExit("--batch-size must be between 1 and 500")
    args.output_dir.parent.mkdir(parents=True, exist_ok=True)
    if args.output_dir.exists() and any(args.output_dir.iterdir()):
        raise SystemExit(f"Output directory is not empty: {args.output_dir}")
    work_dir = args.output_dir.with_name(args.output_dir.name + ".work")
    if work_dir.exists():
        raise SystemExit(f"Temporary work directory already exists; inspect or remove it before retrying: {work_dir}")
    work_dir.mkdir()

    batch: list[str] = []
    batch_index = 0
    recipe_count = 0
    language_counts: dict[str, int] = {}
    ids: set[str] = set()

    def write_batch() -> None:
        nonlocal batch_index
        if not batch:
            return
        batch_index += 1
        name = f"archive_translations_{batch_index:05d}.sql"
        (work_dir / name).write_text("\n".join(batch) + "\n", encoding="utf-8")
        batch.clear()

    for recipe in iter_json_array(args.input):
        recipe_id = recipe.get("id")
        if not recipe_id or recipe_id in ids:
            raise ValueError(f"Missing or duplicate archive recipe id: {recipe_id}")
        ids.add(recipe_id)
        for lang in recipe.get("translation_languages") or []:
            language_counts[lang] = language_counts.get(lang, 0) + 1
        batch.append(insert_sql(recipe_values(recipe)))
        recipe_count += 1
        if len(batch) >= args.batch_size:
            write_batch()
    write_batch()

    manifest = {
        "input": str(args.input),
        "source_sha256": sha256_file(args.input),
        "recipes": recipe_count,
        "batches": batch_index,
        "batch_size": args.batch_size,
        "translation_language_recipe_counts": language_counts,
        "staging_policy": {"source_license": "unverified", "review_status": "pending_review", "import_status": "staging_only", "visibility_status": "private"},
        "required_migrations": ["0004_archive_table.sql", "0005_archive_public_visibility.sql", "0006_archive_localizations.sql", "0009_archive_translation_provenance.sql"],
        "remote_write_performed": False,
    }
    (work_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.output_dir.exists():
        args.output_dir.rmdir()
    work_dir.rename(args.output_dir)
    print(f"Prepared {recipe_count:,} private staging rows in {batch_index:,} SQL batches: {args.output_dir}")
    print("No Wrangler command was run and no database was changed.")


if __name__ == "__main__":
    main()
