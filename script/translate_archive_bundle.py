#!/usr/bin/env python3
"""Export/import resumable FR/AR translation bundles for archive staging.

This script does not call a translation service. Fill the `translation` field in
each language JSONL using the chosen provider, then run `merge` to validate and
attach translations while retaining every original English field.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

LANGS = ("fr", "ar")


def text_units(recipe: dict[str, Any]):
    rid = recipe["id"]
    for field in ("title_original", "description_original", "notes_original"):
        value = recipe.get(field)
        if isinstance(value, str) and value.strip():
            yield field.removesuffix("_original"), value
    for i, item in enumerate(recipe.get("ingredients") or []):
        value = item.get("original_text") or item.get("ingredient_name")
        if isinstance(value, str) and value.strip():
            yield "ingredient", value
    for i, item in enumerate(recipe.get("steps") or []):
        value = item.get("instruction_original")
        if isinstance(value, str) and value.strip():
            yield "instruction", value


def unit_id(field: str, source: str) -> str:
    return hashlib.sha256((field + "\0" + source).encode("utf-8")).hexdigest()


def read_lines(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    with path.open(encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            unit_id = row.get("unit_id")
            value = row.get("translation")
            if not unit_id or not isinstance(value, str) or not value.strip():
                raise ValueError(f"{path}:{line_no}: missing unit_id or translation")
            if unit_id in result:
                raise ValueError(f"{path}:{line_no}: duplicate unit_id {unit_id}")
            result[unit_id] = value.strip()
    return result


def export(args: argparse.Namespace) -> None:
    recipes = json.loads(args.input.read_text(encoding="utf-8"))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    handles = {lang: (args.output_dir / f"archive_translation_{lang}.jsonl").open("w", encoding="utf-8") for lang in LANGS}
    unique: dict[str, tuple[str, str, int]] = {}
    occurrences = 0
    for recipe in recipes:
        for field, source in text_units(recipe):
            occurrences += 1
            key = unit_id(field, source)
            if key in unique:
                prev_field, prev_source, count = unique[key]
                if (prev_field, prev_source) != (field, source):
                    raise ValueError("translation unit hash collision")
                unique[key] = (field, source, count + 1)
            else:
                unique[key] = (field, source, 1)
    try:
        for uid, (field, source, count) in unique.items():
            for lang in LANGS:
                handles[lang].write(json.dumps({
                    "unit_id": uid,
                    "field": field,
                    "source_text": source,
                    "occurrences": count,
                    "target_language": lang,
                    "translation": "",
                }, ensure_ascii=False) + "\n")
    finally:
        for handle in handles.values():
            handle.close()
    print(f"Recipes exported: {len(recipes):,}")
    print(f"Source text occurrences: {occurrences:,}")
    print(f"Unique type-scoped texts: {len(unique):,}; translation units: {len(unique) * 2:,}")
    print(f"Deduplication: {1 - len(unique) / max(1, occurrences):.1%} fewer translations")
    for lang in LANGS:
        print(args.output_dir / f"archive_translation_{lang}.jsonl")


def merge(args: argparse.Namespace) -> None:
    recipes: list[dict[str, Any]] = json.loads(args.input.read_text(encoding="utf-8"))
    expected: dict[str, tuple[str, str]] = {}
    by_id = {r["id"]: r for r in recipes}
    for recipe in recipes:
        for field, source in text_units(recipe):
            expected[unit_id(field, source)] = (field, source)
    translated = {"fr": read_lines(args.fr)}
    if args.ar is not None:
        translated["ar"] = read_lines(args.ar)
    for lang, values in translated.items():
        missing = set(expected) - set(values)
        extra = set(values) - set(expected)
        if missing or extra:
            raise ValueError(
                f"{lang}: expected {len(expected):,} translations, got {len(values):,}; "
                f"missing={len(missing):,}, unknown={len(extra):,}"
            )

    recorded_at = datetime.now(timezone.utc).isoformat()
    provenance: dict[str, dict[str, str]] = {}
    for lang in translated:
        provider = getattr(args, f"{lang}_provider", None) or args.provider
        model = getattr(args, f"{lang}_model", None) or args.model or ""
        provenance[lang] = {"provider": provider, "model": model, "recorded_at": recorded_at}

    for recipe in recipes:
        recipe["translations"] = {}
        for lang in LANGS:
            values = translated.get(lang)
            if values is None:
                recipe["translations"][lang] = None
                recipe[f"title_{lang}"] = None
                recipe[f"description_{lang}"] = None
                recipe[f"notes_{lang}"] = None
                recipe[f"ingredients_{lang}_json"] = None
                recipe[f"steps_{lang}_json"] = None
                continue
            entry: dict[str, Any] = {"ingredients": [], "steps": []}
            for field, source in text_units(recipe):
                value = values[unit_id(field, source)]
                if field in ("title", "description", "notes"):
                    entry[field] = value
                elif field == "ingredient":
                    entry["ingredients"].append(value)
                elif field == "instruction":
                    entry["steps"].append(value)
            recipe["translations"][lang] = entry
            recipe[f"title_{lang}"] = entry.get("title")
            recipe[f"description_{lang}"] = entry.get("description")
            recipe[f"notes_{lang}"] = entry.get("notes")
            recipe[f"ingredients_{lang}_json"] = json.dumps(entry["ingredients"], ensure_ascii=False)
            recipe[f"steps_{lang}_json"] = json.dumps(entry["steps"], ensure_ascii=False)
        recipe["translation_languages"] = list(translated)
        recipe["translation_languages_json"] = json.dumps(list(translated), ensure_ascii=False)
        recipe["translation_provenance"] = provenance
        recipe["translation_provenance_json"] = json.dumps(provenance, ensure_ascii=False)
        recipe["translation_status"] = "translated_unreviewed"
        providers = {entry["provider"] for entry in provenance.values()}
        models = {entry["model"] for entry in provenance.values()}
        recipe["translation_provider"] = next(iter(providers)) if len(providers) == 1 else "multiple"
        recipe["translation_model"] = next(iter(models)) if len(models) == 1 else "see translation_provenance_json"
        recipe["translation_recorded_at"] = recorded_at
        recipe["translation_reviewed_at"] = None

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(recipes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Merged {len(expected) * len(translated):,} translated text units across {len(by_id):,} recipes.")
    print(f"Languages: {', '.join(translated)}")
    print(f"Translation status: translated_unreviewed; output: {args.output}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    exp = sub.add_parser("export", help="Export stable source text units for translation")
    exp.add_argument("--input", type=Path, required=True)
    exp.add_argument("--output-dir", type=Path, required=True)
    exp.set_defaults(func=export)
    imp = sub.add_parser("merge", help="Validate complete FR/AR bundles and merge them")
    imp.add_argument("--input", type=Path, required=True)
    imp.add_argument("--fr", type=Path, required=True)
    imp.add_argument("--ar", type=Path, help="Optional Arabic bundle; omit while only French is being prepared")
    imp.add_argument("--output", type=Path, required=True)
    imp.add_argument("--provider", required=True)
    imp.add_argument("--model", default="")
    imp.add_argument("--fr-provider", help="French-specific provider override")
    imp.add_argument("--fr-model", help="French-specific model override")
    imp.add_argument("--ar-provider", help="Arabic-specific provider override")
    imp.add_argument("--ar-model", help="Arabic-specific model override")
    imp.set_defaults(func=merge)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
