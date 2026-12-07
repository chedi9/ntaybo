#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ntaybo Open Recipe Archive Importer v1
--------------------------------------
Reads Markdown recipes directly from the Open Recipe Archive ZIP and creates
review-only staging files. It NEVER modifies Ntaybo's live recipe or ingredient
JSON files and NEVER extracts the archive to disk.

Default paths assume this script and open-recipe-archive-main.zip are in:
  kitchen-data-factory/scripts/

Outputs:
  kitchen-data-factory/data/imports/open_recipe_archive/
    archive_recipes_staging.json
    archive_recipes_staging.csv
    archive_ingredients_unmatched.csv
    archive_duplicate_candidates.csv
    archive_parse_errors.csv
    archive_import_summary.json

Run:
  python ntaybo_archive_importer_v1.py
  python ntaybo_archive_importer_v1.py --zip "C:\\path\\archive.zip"
  python ntaybo_archive_importer_v1.py --sample-limit 500
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
import time
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
DEFAULT_ZIP = SCRIPT_DIR / "open-recipe-archive-main.zip"
RECIPES_PATH = PROJECT_ROOT / "data" / "recipes" / "sample_recipes.json"
INGREDIENTS_PATH = PROJECT_ROOT / "data" / "ingredients" / "tunisian_ingredients.json"
OUTPUT_DIR = PROJECT_ROOT / "data" / "imports" / "open_recipe_archive"

SUPPORTED_RECIPE_EXTENSIONS = {".md", ".markdown"}
MAX_MEMBER_BYTES = 2 * 1024 * 1024
MAX_TOTAL_READ_BYTES = 2 * 1024 * 1024 * 1024

SECTION_ALIASES = {
    "ingredients": {"ingredient", "ingredients", "what you need", "you will need"},
    "instructions": {
        "instructions", "instruction", "directions", "method", "preparation",
        "procedure", "how to make", "steps", "cooking method",
    },
    "description": {"description", "introduction", "about"},
    "notes": {"notes", "tips", "serving suggestions", "to serve"},
}

FRACTION_CHARS = {
    "½": "1/2", "⅓": "1/3", "⅔": "2/3", "¼": "1/4", "¾": "3/4",
    "⅛": "1/8", "⅜": "3/8", "⅝": "5/8", "⅞": "7/8",
}
NUMBER_WORDS = {
    "a": None, "an": None, "one": 1, "two": 2, "three": 3, "four": 4,
    "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "half": 0.5, "quarter": 0.25,
    "third": 1/3, "a half": 0.5, "a quarter": 0.25,
}
UNIT_WORDS = {
    "g", "kg", "gram", "grams", "kilogram", "kilograms", "mg",
    "ml", "l", "litre", "litres", "liter", "liters",
    "tsp", "teaspoon", "teaspoons", "tbsp", "tablespoon", "tablespoons",
    "cup", "cups", "pint", "pints", "quart", "quarts", "gill", "gills",
    "oz", "ounce", "ounces", "lb", "lbs", "pound", "pounds",
    "clove", "cloves", "slice", "slices", "piece", "pieces",
    "can", "cans", "tin", "tins", "bottle", "bottles", "packet", "packets",
    "bunch", "bunches", "sprig", "sprigs", "pinch", "pinches", "dash", "dashes",
}

def progress(label: str, current: int, total: int, started: float, width: int = 28) -> None:
    if total <= 0:
        return
    ratio = min(1.0, current / total)
    filled = int(width * ratio)
    bar = "█" * filled + "─" * (width - filled)
    elapsed = time.monotonic() - started
    pct = ratio * 100
    rate = current / elapsed if elapsed > 0 else 0
    remaining = (total - current) / rate if rate > 0 else 0
    msg = f"\r{label:<23} [{bar}] {current:,}/{total:,} {pct:5.1f}%  elapsed {elapsed:,.0f}s  ETA {remaining:,.0f}s"
    print(msg[:150].ljust(150), end="", flush=True)
    if current >= total:
        print()

def norm(value: Any) -> str:
    text = str(value or "").casefold().strip()
    text = text.replace("&", " and ")
    text = re.sub(r"['’]", "", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()

def load_json_list(path: Path, label: str) -> List[dict]:
    if not path.exists():
        print(f"WARNING: {label} file not found: {path}")
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        print(f"WARNING: Could not read {label} JSON: {exc}")
        return []
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict):
        for key in ("recipes", "ingredients", "data", "items"):
            if isinstance(data.get(key), list):
                return [x for x in data[key] if isinstance(x, dict)]
    print(f"WARNING: {label} JSON root is not a recognized list.")
    return []

def ingredient_lookup(ingredients: Sequence[dict]) -> Dict[str, dict]:
    lookup: Dict[str, dict] = {}
    for item in ingredients:
        iid = item.get("id")
        names = [
            item.get("canonical_name"), item.get("name_ar"), item.get("name_fr")
        ]
        aliases = item.get("aliases") or []
        if isinstance(aliases, str):
            aliases = [aliases]
        names.extend(aliases if isinstance(aliases, list) else [])
        for name in names:
            key = norm(name)
            if key and key not in lookup:
                lookup[key] = item
    return lookup

def clean_markdown_line(line: str) -> str:
    line = line.strip()
    line = re.sub(r"^\s{0,3}(?:[-*+]\s+|\d+[.)]\s+|>\s*)", "", line)
    line = re.sub(r"\s+", " ", line)
    return line.strip(" \t")

def heading_name(line: str) -> Optional[str]:
    m = re.match(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$", line)
    if not m:
        return None
    return norm(m.group(1).strip(" :"))

def extract_frontmatter(text: str) -> Tuple[Dict[str, str], str]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    metadata: Dict[str, str] = {}
    if lines and lines[0].strip() == "---":
        end = next((i for i in range(1, min(len(lines), 100)) if lines[i].strip() in {"---", "..."}), None)
        if end is not None:
            for line in lines[1:end]:
                m = re.match(r"^\s*([A-Za-z0-9_-]+)\s*:\s*(.*?)\s*$", line)
                if m:
                    metadata[m.group(1).casefold()] = m.group(2).strip().strip('"').strip("'")
            lines = lines[end + 1:]
    return metadata, "\n".join(lines)

def extract_title(metadata: Dict[str, str], body: str, member_path: str) -> str:
    for key in ("title", "name", "recipe"):
        if metadata.get(key):
            return metadata[key].strip()
    for line in body.splitlines():
        m = re.match(r"^\s{0,3}#\s+(.+?)\s*#*\s*$", line)
        if m:
            return m.group(1).strip().strip('"')
    # Some archive Markdown files store title as a plain key/value line.
    for line in body.splitlines()[:15]:
        m = re.match(r"^\s*title\s*:\s*[\"']?(.*?)[\"']?\s*$", line, re.I)
        if m and m.group(1):
            return m.group(1).strip()
    stem = Path(member_path).stem
    return re.sub(r"[-_]+", " ", stem).strip().title()

def split_sections(body: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = defaultdict(list)
    current = "other"
    for raw in body.splitlines():
        heading = heading_name(raw)
        if heading:
            matched = None
            for section, aliases in SECTION_ALIASES.items():
                if heading in {norm(x) for x in aliases}:
                    matched = section
                    break
            current = matched or "other"
            continue
        stripped = raw.strip()
        if not stripped or stripped in {"---", "***"}:
            continue
        sections[current].append(stripped)
    return sections

def looks_like_ingredient(line: str) -> bool:
    s = clean_markdown_line(line)
    if not s or len(s) > 240:
        return False
    if re.match(r"^(?:step\s*)?\d+[.)]\s*$", s, re.I):
        return False
    return len(s.split()) <= 32 and not re.search(r"\b(preheat|bake for|stir until|serve hot|cook until|mix well)\b", s, re.I)

def extract_lists(lines: Sequence[str]) -> List[str]:
    result = []
    for line in lines:
        s = clean_markdown_line(line)
        if s and not s.startswith("<!--"):
            # Ignore common metadata labels, but preserve actual recipe text.
            if re.match(r"^(?:yield|serves|prep(?:aration)? time|cook(?:ing)? time)\s*:", s, re.I):
                continue
            result.append(s)
    return result

def fallback_extract(body: str, sections: Dict[str, List[str]]) -> Tuple[List[str], List[str]]:
    ingredients = extract_lists(sections.get("ingredients", []))
    instructions = extract_lists(sections.get("instructions", []))
    if ingredients and instructions:
        return ingredients, instructions

    # Archive variants sometimes use bold labels instead of Markdown headings.
    lines = [x.strip() for x in body.splitlines() if x.strip()]
    mode = None
    for line in lines:
        label = norm(re.sub(r"[*_:#]", "", line))
        if label in {norm(x) for x in SECTION_ALIASES["ingredients"]}:
            mode = "ingredients"
            continue
        if label in {norm(x) for x in SECTION_ALIASES["instructions"]}:
            mode = "instructions"
            continue
        cleaned = clean_markdown_line(line)
        if mode == "ingredients" and looks_like_ingredient(cleaned):
            ingredients.append(cleaned)
        elif mode == "instructions" and len(cleaned) > 12:
            instructions.append(cleaned)

    # Last-resort structured extraction: use list-like short lines as ingredients
    # and longer numbered/prose lines as method. Never fabricate either section.
    if not ingredients or not instructions:
        candidates = [clean_markdown_line(x) for x in lines]
        candidates = [x for x in candidates if x and not x.startswith("#")]
        if not ingredients:
            ingredients = [x for x in candidates if looks_like_ingredient(x) and not re.match(r"^\d+[.)]", x)]
        if not instructions:
            instructions = [x for x in candidates if len(x) > 35 and re.search(
                r"\b(add|mix|put|place|stir|cook|bake|boil|fry|serve|heat|pour|beat|fold|remove|cut|wash|grind|season|leave|allow|cover|preheat)\b",
                x, re.I
            )]
    # Preserve order while removing exact duplicate lines.
    return list(dict.fromkeys(ingredients)), list(dict.fromkeys(instructions))

def parse_number_prefix(text: str) -> Tuple[Optional[float], str]:
    raw = text.strip()
    for char, replacement in FRACTION_CHARS.items():
        raw = raw.replace(char, " " + replacement)
    raw = re.sub(r"^about\s+", "", raw, flags=re.I)
    raw = re.sub(r"^(?:a|an)\s+(?=(?:few|little|handful|pinch|dash)\b)", "", raw, flags=re.I)

    # Numeric mixed fraction: 1 1/2, 1-1/2, or 1½
    m = re.match(r"^(\d+)\s+(\d+)\s*/\s*(\d+)\b\s*(.*)$", raw)
    if m:
        denominator = int(m.group(3))
        if denominator:
            return int(m.group(1)) + int(m.group(2)) / denominator, m.group(4).strip()
    m = re.match(r"^(\d+)\s*[- ]\s*(\d+)\s*/\s*(\d+)\b\s*(.*)$", raw)
    if m:
        denominator = int(m.group(3))
        if denominator:
            return int(m.group(1)) + int(m.group(2)) / denominator, m.group(4).strip()
    m = re.match(r"^(\d+)\s*/\s*(\d+)\b\s*(.*)$", raw)
    if m and int(m.group(2)):
        return int(m.group(1)) / int(m.group(2)), m.group(3).strip()
    m = re.match(r"^(\d+(?:\.\d+)?)\s*(.*)$", raw)
    if m:
        return float(m.group(1)), m.group(2).strip()

    words = raw.split()
    if words:
        first = words[0].casefold().strip(",")
        if first in NUMBER_WORDS:
            value = NUMBER_WORDS[first]
            rest = " ".join(words[1:]).strip()
            # "a pound" and "one pound"; "a few" remains qualitative.
            if value is None and rest:
                second = rest.split()[0].casefold()
                if second in UNIT_WORDS:
                    return 1.0, rest
            if value is not None:
                return float(value), rest
        if len(words) >= 2 and (words[0].casefold(), words[1].casefold()) in {
            ("a", "half"), ("a", "quarter")
        }:
            return (0.5 if words[1].casefold() == "half" else 0.25), " ".join(words[2:])
    return None, text.strip()

def parse_ingredient(line: str) -> dict:
    original = clean_markdown_line(line)
    quantity, remainder = parse_number_prefix(original)
    unit = None
    name = remainder.strip()
    if quantity is not None:
        parts = remainder.split()
        if parts and parts[0].casefold().strip(".,") in UNIT_WORDS:
            unit = parts[0].strip(".,")
            name = " ".join(parts[1:]).strip()
        # Keep the entire source expression even when unit parsing is uncertain.
    else:
        # Qualitative leading expressions are preserved, not converted to numbers.
        m = re.match(r"^(to taste|as required|as needed|a little|some|a few|few|quant\.?\s*suff\.?|quantity sufficient)\s+(.*)$", original, re.I)
        if m:
            unit = m.group(1)
            name = m.group(2).strip()
    name = name.strip(" ,;:-")
    return {
        "original_text": original,
        "quantity": quantity,
        "unit": unit,
        "ingredient_name": name or original,
        "quantity_is_estimated": False,
    }

def parse_recipe(member_path: str, raw: bytes) -> dict:
    text = raw.decode("utf-8-sig", errors="replace")
    metadata, body = extract_frontmatter(text)
    title = extract_title(metadata, body, member_path)
    sections = split_sections(body)
    ingredients, instructions = fallback_extract(body, sections)
    description_lines = extract_lists(sections.get("description", []))
    notes = extract_lists(sections.get("notes", []))
    parsed_ingredients = [parse_ingredient(x) for x in ingredients if x.strip()]
    instructions = [re.sub(r"^\s*(?:step\s*)?\d+[.)]\s*", "", x, flags=re.I).strip() for x in instructions]
    instructions = [x for x in instructions if x and not re.fullmatch(r"(?:step\s*)?\d+", x, re.I)]

    collection = ""
    parts = member_path.replace("\\", "/").split("/")
    if "collections" in parts:
        i = parts.index("collections")
        if len(parts) > i + 1:
            collection = parts[i + 1]

    digest = hashlib.sha256(member_path.encode("utf-8")).hexdigest()[:16]
    flags = []
    combined = " ".join([title] + ingredients + instructions).casefold()
    if re.search(r"\b(saltpetre|saltpeter|curing salt|cure|curing|smoke|smoking|preserv(?:e|ing|ation))\b", combined):
        flags.append("historical_preservation_or_curing_review")
    if re.search(r"\b(wine|beer|ale|brandy|gin|rum|whisky|whiskey|vodka|sherry|claret|port wine|liqueur)\b", combined):
        flags.append("contains_or_mentions_alcohol")
    if re.search(r"\b(raw egg|uncooked egg|raw meat|uncooked meat)\b", combined):
        flags.append("special_food_handling_review")

    quality = []
    if not title:
        quality.append("missing_title")
    if not parsed_ingredients:
        quality.append("missing_ingredients")
    if not instructions:
        quality.append("missing_instructions")
    if len(instructions) == 1 and len(instructions[0]) < 35:
        quality.append("very_short_instruction")
    if len(instructions) < 2:
        quality.append("few_or_no_instructions")
    if any(re.fullmatch(r"(?:step\s*)?\d+", x, re.I) for x in instructions):
        quality.append("placeholder_instruction")

    return {
        "id": f"rec_openarchive_{digest}",
        "slug": re.sub(r"[^a-z0-9]+", "-", norm(title)).strip("-"),
        "title_original": title,
        "title_ar": None,
        "title_fr": None,
        "description_original": " ".join(description_lines) if description_lines else None,
        "language": "undetermined",
        "cuisine": None,
        "categories": [],
        "difficulty": None,
        "prep_minutes": None,
        "cook_minutes": None,
        "default_servings": None,
        "estimated_cost_tnd": None,
        "ingredients": parsed_ingredients,
        "steps": [
            {"step_number": i + 1, "instruction_original": step, "duration_minutes": None}
            for i, step in enumerate(instructions)
        ],
        "notes_original": notes,
        "source_name": "Open Recipe Archive",
        "source_collection": collection or None,
        "source_path": member_path,
        "source_url": "https://github.com/AdamBouhmad/open-recipe-archive",
        "review_status": "pending_review",
        "import_status": "staging_only",
        "quality_flags": quality,
        "safety_review_flags": flags,
        "raw_metadata": metadata,
    }

def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze and stage Open Recipe Archive Markdown recipes for Ntaybo.")
    parser.add_argument("--zip", dest="zip_path", default=str(DEFAULT_ZIP), help="Path to Open Recipe Archive ZIP.")
    parser.add_argument("--sample-limit", type=int, default=0, help="Process only the first N Markdown files (0 = all).")
    parser.add_argument("--max-member-mb", type=float, default=2.0, help="Skip Markdown members larger than this many MB.")
    args = parser.parse_args()

    zip_path = Path(args.zip_path).expanduser()
    if not zip_path.is_absolute():
        zip_path = (Path.cwd() / zip_path).resolve()
    if not zip_path.is_file():
        print(f"ERROR: ZIP file not found: {zip_path}")
        return 2

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print("=" * 76)
    print("NTAYBO OPEN RECIPE ARCHIVE IMPORTER v1")
    print("=" * 76)
    print(f"ZIP: {zip_path}")
    print(f"Output: {OUTPUT_DIR}")
    print("SAFE MODE: live recipe and ingredient databases will NOT be modified.")
    print("The ZIP will be read directly; no bulk extraction will occur.")
    print()

    recipes_db = load_json_list(RECIPES_PATH, "Existing recipe database")
    ingredients_db = load_json_list(INGREDIENTS_PATH, "Ingredient catalogue")
    existing_titles = defaultdict(list)
    for rec in recipes_db:
        title = rec.get("title_en") or rec.get("title_fr") or rec.get("title_ar") or rec.get("title") or ""
        key = norm(title)
        if key:
            existing_titles[key].append(rec.get("id", ""))

    lookup = ingredient_lookup(ingredients_db)
    print(f"Existing recipes loaded: {len(recipes_db):,}")
    print(f"Ingredient catalogue loaded: {len(ingredients_db):,}")
    print(f"Ingredient lookup aliases: {len(lookup):,}")
    print()

    started = time.monotonic()
    staged: List[dict] = []
    unmatched_rows = []
    duplicate_rows = []
    error_rows = []
    stats = Counter()
    collection_counts = Counter()
    title_seen = defaultdict(list)
    total_bytes = 0

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            members = [
                info for info in zf.infolist()
                if not info.is_dir() and Path(info.filename).suffix.casefold() in SUPPORTED_RECIPE_EXTENSIONS
            ]
            if args.sample_limit > 0:
                members = members[:args.sample_limit]
            total = len(members)
            print(f"Markdown candidates selected: {total:,}")
            print("Stage 1/3: Parsing archive members...")
            parse_started = time.monotonic()

            max_member = int(args.max_member_mb * 1024 * 1024)
            for idx, info in enumerate(members, 1):
                stats["files_seen"] += 1
                member = info.filename
                if info.file_size > max_member:
                    stats["skipped_too_large"] += 1
                    error_rows.append({"source_path": member, "error": "member_exceeds_size_limit", "size_bytes": info.file_size})
                    progress("Parsing recipes", idx, total, parse_started)
                    continue
                if total_bytes + info.file_size > MAX_TOTAL_READ_BYTES:
                    stats["stopped_total_read_limit"] += 1
                    error_rows.append({"source_path": member, "error": "total_uncompressed_read_limit_reached", "size_bytes": info.file_size})
                    break
                try:
                    raw = zf.read(info)
                    total_bytes += len(raw)
                    recipe = parse_recipe(member, raw)
                    stats["parsed"] += 1
                    collection_counts[recipe.get("source_collection") or "(unknown)"] += 1

                    title_key = norm(recipe.get("title_original"))
                    existing = existing_titles.get(title_key, []) if title_key else []
                    if existing:
                        recipe["duplicate_status"] = "title_match_existing_database"
                        duplicate_rows.append({
                            "title": recipe["title_original"], "source_path": member,
                            "duplicate_type": "existing_database_title",
                            "existing_recipe_ids": "|".join(str(x) for x in existing),
                        })
                        stats["existing_title_matches"] += 1
                    elif title_key and title_seen[title_key]:
                        recipe["duplicate_status"] = "title_match_within_archive"
                        duplicate_rows.append({
                            "title": recipe["title_original"], "source_path": member,
                            "duplicate_type": "archive_title_match",
                            "existing_recipe_ids": "|".join(title_seen[title_key]),
                        })
                        stats["archive_title_matches"] += 1
                    else:
                        recipe["duplicate_status"] = "no_exact_title_match"
                    if title_key:
                        title_seen[title_key].append(recipe["id"])

                    mapped = 0
                    for ing in recipe["ingredients"]:
                        match = lookup.get(norm(ing["ingredient_name"]))
                        if match:
                            ing["ingredient_id"] = match.get("id")
                            ing["catalogue_match"] = "exact_alias"
                            mapped += 1
                        else:
                            ing["ingredient_id"] = None
                            ing["catalogue_match"] = "unmatched"
                            unmatched_rows.append({
                                "recipe_id": recipe["id"], "recipe_title": recipe["title_original"],
                                "source_path": member, "ingredient_original": ing["original_text"],
                                "ingredient_name": ing["ingredient_name"],
                            })
                    recipe["ingredient_catalogue_matches"] = mapped
                    recipe["ingredient_catalogue_unmatched"] = len(recipe["ingredients"]) - mapped

                    if recipe["safety_review_flags"]:
                        recipe["review_bucket"] = "special_review"
                        stats["special_review"] += 1
                    elif recipe["quality_flags"]:
                        recipe["review_bucket"] = "incomplete_or_quality_review"
                        stats["quality_review"] += 1
                    elif recipe["duplicate_status"] != "no_exact_title_match":
                        recipe["review_bucket"] = "duplicate_review"
                        stats["duplicate_review"] += 1
                    else:
                        recipe["review_bucket"] = "standard_review"
                        stats["standard_review"] += 1

                    # The source recipe stays review-only. This is not the live schema.
                    staged.append(recipe)
                except Exception as exc:
                    stats["parse_errors"] += 1
                    error_rows.append({"source_path": member, "error": f"{type(exc).__name__}: {exc}", "size_bytes": info.file_size})
                progress("Parsing recipes", idx, total, parse_started)

    except zipfile.BadZipFile:
        print("ERROR: The ZIP file is damaged or is not a valid ZIP archive.")
        return 3
    except Exception as exc:
        print(f"ERROR while reading ZIP: {type(exc).__name__}: {exc}")
        return 4

    print()
    print("Stage 2/3: Writing review-only staging files...")
    write_started = time.monotonic()

    json_path = OUTPUT_DIR / "archive_recipes_staging.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(staged, f, ensure_ascii=False, indent=2)

    def write_csv(path: Path, rows: List[dict], fields: List[str]) -> None:
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)

    flat_rows = []
    for r in staged:
        flat_rows.append({
            "id": r["id"], "title": r["title_original"], "collection": r["source_collection"],
            "ingredient_count": len(r["ingredients"]), "instruction_count": len(r["steps"]),
            "mapped_ingredients": r["ingredient_catalogue_matches"],
            "unmatched_ingredients": r["ingredient_catalogue_unmatched"],
            "duplicate_status": r["duplicate_status"], "review_bucket": r["review_bucket"],
            "quality_flags": "|".join(r["quality_flags"]),
            "safety_review_flags": "|".join(r["safety_review_flags"]),
            "source_path": r["source_path"],
        })
    write_csv(OUTPUT_DIR / "archive_recipes_staging.csv", flat_rows, [
        "id", "title", "collection", "ingredient_count", "instruction_count",
        "mapped_ingredients", "unmatched_ingredients", "duplicate_status",
        "review_bucket", "quality_flags", "safety_review_flags", "source_path",
    ])
    write_csv(OUTPUT_DIR / "archive_ingredients_unmatched.csv", unmatched_rows, [
        "recipe_id", "recipe_title", "source_path", "ingredient_original", "ingredient_name",
    ])
    write_csv(OUTPUT_DIR / "archive_duplicate_candidates.csv", duplicate_rows, [
        "title", "source_path", "duplicate_type", "existing_recipe_ids",
    ])
    write_csv(OUTPUT_DIR / "archive_parse_errors.csv", error_rows, [
        "source_path", "error", "size_bytes",
    ])

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "zip_path": str(zip_path),
        "zip_size_bytes": zip_path.stat().st_size,
        "mode": "staging_only_no_live_database_writes",
        "sample_limit": args.sample_limit,
        "markdown_files_selected": len(members),
        "files_seen": stats["files_seen"],
        "recipes_parsed": len(staged),
        "skipped_too_large": stats["skipped_too_large"],
        "parse_errors": stats["parse_errors"],
        "uncompressed_bytes_read": total_bytes,
        "existing_recipe_count": len(recipes_db),
        "ingredient_catalogue_count": len(ingredients_db),
        "ingredient_exact_alias_lookup_count": len(lookup),
        "recipes_with_existing_title_match": stats["existing_title_matches"],
        "recipes_with_archive_title_match": stats["archive_title_matches"],
        "review_buckets": {
            "standard_review": stats["standard_review"],
            "quality_review": stats["quality_review"],
            "special_review": stats["special_review"],
            "duplicate_review": stats["duplicate_review"],
        },
        "recipes_with_unmatched_ingredients": len({x["recipe_id"] for x in unmatched_rows}),
        "unmatched_ingredient_rows": len(unmatched_rows),
        "collection_counts": dict(collection_counts),
        "output_files": {
            "staging_json": str(json_path),
            "staging_csv": str(OUTPUT_DIR / "archive_recipes_staging.csv"),
            "unmatched_ingredients_csv": str(OUTPUT_DIR / "archive_ingredients_unmatched.csv"),
            "duplicate_candidates_csv": str(OUTPUT_DIR / "archive_duplicate_candidates.csv"),
            "parse_errors_csv": str(OUTPUT_DIR / "archive_parse_errors.csv"),
        },
        "important_limitations": [
            "This is a conservative first-pass Markdown parser; inspect samples before production integration.",
            "Ingredient catalogue mapping uses exact normalized aliases only; no fuzzy or semantic matching is performed.",
            "Duplicate detection is exact normalized title matching only, not semantic recipe deduplication.",
            "Quantities are parsed only when a clear leading number or recognized number word exists; original ingredient text is always retained.",
            "No cooking times, servings, translations, costs, or difficulty values are invented.",
            "All staged recipes remain pending_review and are not compatible for direct replacement of the live database without a separate reviewed converter.",
        ],
    }
    summary_path = OUTPUT_DIR / "archive_import_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    progress("Writing reports", 1, 1, write_started)
    elapsed = time.monotonic() - started
    print()
    print("=" * 76)
    print("ARCHIVE ANALYSIS COMPLETE")
    print("=" * 76)
    print(f"Markdown files selected:        {len(members):,}")
    print(f"Recipes parsed into staging:     {len(staged):,}")
    print(f"Existing-title matches:          {stats['existing_title_matches']:,}")
    print(f"Within-archive title matches:    {stats['archive_title_matches']:,}")
    print(f"Recipes with unmatched items:    {len({x['recipe_id'] for x in unmatched_rows}):,}")
    print(f"Unmatched ingredient rows:       {len(unmatched_rows):,}")
    print(f"Parse errors:                    {stats['parse_errors']:,}")
    print(f"Elapsed time:                    {elapsed:,.1f} seconds")
    print()
    print("Review buckets:")
    print(f"  Standard review:               {stats['standard_review']:,}")
    print(f"  Quality review:                {stats['quality_review']:,}")
    print(f"  Special review:                {stats['special_review']:,}")
    print(f"  Duplicate review:              {stats['duplicate_review']:,}")
    print()
    print(f"REPORTS: {OUTPUT_DIR}")
    print("IMPORTANT: No live Ntaybo database files were changed.")
    print("Next: inspect archive_import_summary.json and the CSV reports before integration.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
