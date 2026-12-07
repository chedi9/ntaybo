#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ntaybo Open Recipe Archive Importer v2
--------------------------------------
Safer, review-only importer for Open Recipe Archive Markdown files.

Key changes from v1:
- Only considers Markdown under collections/<collection>/recipes/.
- Writes to a NEW open_recipe_archive_v2 folder; v1 reports are preserved.
- Improves quantity/unit parsing, including "3 cups of sugar",
  "1 quart of water", "6 decagrams (4 lots) butter", and
  "juice of 2 lemons".
- Preserves the complete original ingredient expression and any alternate
  quantity note; does not invent missing amounts.
- Separates duplicate-candidate counts from mutually exclusive review buckets.
- Adds source-path and extraction diagnostics.
- Never modifies live Ntaybo recipe or ingredient JSON files.

Run from CMD:
  python ntaybo_archive_importer_v2.py
  python ntaybo_archive_importer_v2.py --sample-limit 500
  python ntaybo_archive_importer_v2.py --zip "C:\\path\\open-recipe-archive-main.zip"
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import time
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
DEFAULT_ZIP = SCRIPT_DIR / "open-recipe-archive-main.zip"
RECIPES_PATH = PROJECT_ROOT / "data" / "recipes" / "sample_recipes.json"
INGREDIENTS_PATH = PROJECT_ROOT / "data" / "ingredients" / "tunisian_ingredients.json"

# Keep v1 outputs intact. v2 writes into a separate directory.
OUTPUT_DIR = PROJECT_ROOT / "data" / "imports" / "open_recipe_archive_v2"

SUPPORTED_RECIPE_EXTENSIONS = {".md", ".markdown"}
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
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "half": 0.5, "quarter": 0.25,
    "third": 1 / 3,
}
UNIT_ALIASES = {
    "g": "g", "gram": "g", "grams": "g",
    "kg": "kg", "kilogram": "kg", "kilograms": "kg",
    "mg": "mg", "milligram": "mg", "milligrams": "mg",
    "decagram": "dag", "decagrams": "dag", "dag": "dag",
    "ml": "ml", "milliliter": "ml", "milliliters": "ml",
    "millilitre": "ml", "millilitres": "ml",
    "l": "l", "liter": "l", "liters": "l", "litre": "l", "litres": "l",
    "tsp": "tsp", "teaspoon": "tsp", "teaspoons": "tsp",
    "tbsp": "tbsp", "tablespoon": "tbsp", "tablespoons": "tbsp",
    "cup": "cup", "cups": "cup",
    "pint": "pint", "pints": "pint", "quart": "quart", "quarts": "quart",
    "gill": "gill", "gills": "gill",
    "oz": "oz", "ounce": "oz", "ounces": "oz",
    "lb": "lb", "lbs": "lb", "pound": "lb", "pounds": "lb",
    "clove": "clove", "cloves": "clove",
    "slice": "slice", "slices": "slice", "piece": "piece", "pieces": "piece",
    "can": "can", "cans": "can", "tin": "tin", "tins": "tin",
    "bottle": "bottle", "bottles": "bottle", "packet": "packet", "packets": "packet",
    "bunch": "bunch", "bunches": "bunch", "sprig": "sprig", "sprigs": "sprig",
    "pinch": "pinch", "pinches": "pinch", "dash": "dash", "dashes": "dash",
    "handful": "handful", "handfuls": "handful",
    "loaf": "loaf", "loaves": "loaf", "drop": "drop", "drops": "drop",
}
UNIT_PATTERN = "|".join(
    re.escape(x) for x in sorted(UNIT_ALIASES, key=len, reverse=True)
)
QUALITATIVE_PREFIX = re.compile(
    r"^(to taste|as required|as needed|a little|little|some|a few|few|"
    r"quant\.?\s*suff\.?|quantity sufficient|for frying|for serving|"
    r"as desired)\b\s*(.*)$", re.I
)

def progress(label: str, current: int, total: int, started: float, width: int = 26) -> None:
    if total <= 0:
        return
    ratio = min(1.0, current / total)
    filled = int(width * ratio)
    bar = "#" * filled + "-" * (width - filled)
    elapsed = time.monotonic() - started
    rate = current / elapsed if elapsed > 0 else 0
    eta = (total - current) / rate if rate else 0
    msg = (f"\r{label:<22} [{bar}] {current:,}/{total:,} "
           f"{ratio * 100:5.1f}%  elapsed {elapsed:,.0f}s  ETA {eta:,.0f}s")
    print(msg[:150].ljust(150), end="", flush=True)
    if current >= total:
        print()

def norm(value: Any) -> str:
    text = str(value or "").casefold().strip().replace("&", " and ")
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
        names = [item.get("canonical_name"), item.get("name_ar"), item.get("name_fr")]
        aliases = item.get("aliases") or []
        if isinstance(aliases, str):
            aliases = [aliases]
        if isinstance(aliases, list):
            names.extend(aliases)
        for name in names:
            key = norm(name)
            if key and key not in lookup:
                lookup[key] = item
    return lookup

def is_recipe_markdown_path(filename: str) -> bool:
    """Accept only collections/<collection>/recipes/<file>.md paths."""
    parts = [p for p in filename.replace("\\", "/").split("/") if p]
    lower = [p.casefold() for p in parts]
    if len(parts) < 4:
        return False
    try:
        i = lower.index("collections")
    except ValueError:
        return False
    return (
        i + 2 < len(parts)
        and lower[i + 2] == "recipes"
        and i + 3 < len(parts)
        and Path(parts[-1]).suffix.casefold() in SUPPORTED_RECIPE_EXTENSIONS
    )

def clean_markdown_line(line: str) -> str:
    line = line.strip()
    line = re.sub(r"^\s{0,3}(?:[-*+]\s+|\d+[.)]\s+|>\s*)", "", line)
    line = re.sub(r"\s+", " ", line)
    return line.strip(" \t")

def heading_name(line: str) -> Optional[str]:
    m = re.match(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$", line)
    return norm(m.group(1).strip(" :")) if m else None

def extract_frontmatter(text: str) -> Tuple[Dict[str, str], str]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    metadata: Dict[str, str] = {}
    if lines and lines[0].strip() == "---":
        end = next((i for i in range(1, min(len(lines), 100))
                    if lines[i].strip() in {"---", "..."}), None)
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
    for line in body.splitlines()[:15]:
        m = re.match(r"^\s*title\s*:\s*[\"']?(.*?)[\"']?\s*$", line, re.I)
        if m and m.group(1):
            return m.group(1).strip()
    return re.sub(r"[-_]+", " ", Path(member_path).stem).strip().title()

def split_sections(body: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = defaultdict(list)
    aliases = {section: {norm(x) for x in values}
               for section, values in SECTION_ALIASES.items()}
    current = "other"
    for raw in body.splitlines():
        heading = heading_name(raw)
        if heading:
            current = next((s for s, names in aliases.items() if heading in names), "other")
            continue
        stripped = raw.strip()
        if not stripped or stripped in {"---", "***"}:
            continue
        sections[current].append(stripped)
    return sections

def looks_like_ingredient(line: str) -> bool:
    s = clean_markdown_line(line)
    if not s or len(s) > 240 or len(s.split()) > 32:
        return False
    if re.match(r"^(?:step\s*)?\d+[.)]?\s*$", s, re.I):
        return False
    if re.search(r"\b(preheat|bake for|stir until|serve hot|cook until|mix well)\b", s, re.I):
        return False
    return True

def extract_lists(lines: Sequence[str]) -> List[str]:
    result = []
    for line in lines:
        s = clean_markdown_line(line)
        if not s or s.startswith("<!--"):
            continue
        if re.match(r"^(?:yield|serves|prep(?:aration)? time|cook(?:ing)? time)\s*:", s, re.I):
            continue
        result.append(s)
    return result

def fallback_extract(body: str, sections: Dict[str, List[str]]) -> Tuple[List[str], List[str], str]:
    ingredients = extract_lists(sections.get("ingredients", []))
    instructions = extract_lists(sections.get("instructions", []))
    extraction_method = "markdown_headings" if ingredients or instructions else "fallback"
    if ingredients and instructions:
        return list(dict.fromkeys(ingredients)), list(dict.fromkeys(instructions)), extraction_method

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

    if not ingredients or not instructions:
        candidates = [clean_markdown_line(x) for x in lines]
        candidates = [x for x in candidates if x and not x.startswith("#")]
        if not ingredients:
            ingredients = [x for x in candidates
                           if looks_like_ingredient(x) and not re.match(r"^\d+[.)]", x)]
        if not instructions:
            verb = r"\b(add|mix|put|place|stir|cook|bake|boil|fry|serve|heat|pour|beat|fold|remove|cut|wash|grind|season|leave|allow|cover|preheat)\b"
            instructions = [x for x in candidates if len(x) > 35 and re.search(verb, x, re.I)]
    return list(dict.fromkeys(ingredients)), list(dict.fromkeys(instructions)), extraction_method

def parse_number_prefix(text: str) -> Tuple[Optional[float], str]:
    raw = text.strip()
    for char, replacement in FRACTION_CHARS.items():
        raw = raw.replace(char, " " + replacement)
    raw = re.sub(r"^about\s+", "", raw, flags=re.I)
    patterns = [
        r"^(\d+)\s+(\d+)\s*/\s*(\d+)\b\s*(.*)$",
        r"^(\d+)\s*[- ]\s*(\d+)\s*/\s*(\d+)\b\s*(.*)$",
    ]
    for pattern in patterns:
        m = re.match(pattern, raw)
        if m and int(m.group(3)):
            return int(m.group(1)) + int(m.group(2)) / int(m.group(3)), m.group(4).strip()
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
            return float(NUMBER_WORDS[first]), " ".join(words[1:]).strip()
        if first in {"a", "an"} and len(words) > 1:
            second = words[1].casefold().strip(",")
            if second in UNIT_ALIASES:
                return 1.0, " ".join(words[1:]).strip()
    return None, text.strip()

def parse_ingredient(line: str) -> dict:
    original = clean_markdown_line(line)
    result = {
        "original_text": original,
        "quantity": None,
        "unit": None,
        "ingredient_name": original.strip(" ,;:-") or original,
        "quantity_note": None,
        "quantity_pattern": None,
        "quantity_is_estimated": False,
    }

    # Embedded-count forms: "juice of 2 lemons", "zest of 1 lemon".
    embedded = re.match(
        r"^(juice|zest|rind|peel)\s+of\s+(\d+(?:\.\d+)?)\s+(.+)$",
        original, re.I
    )
    if embedded:
        kind, amount, produce = embedded.groups()
        produce_clean = produce.strip()
        singular = produce_clean[:-1] if produce_clean.casefold().endswith("s") else produce_clean
        result.update({
            "quantity": float(amount),
            "unit": produce_clean,
            "ingredient_name": f"{singular} {kind.lower()}",
            "quantity_pattern": "embedded_count",
        })
        return result

    quantity, remainder = parse_number_prefix(original)
    if quantity is not None:
        result["quantity"] = quantity
        result["quantity_pattern"] = "leading_quantity"

        # Match known unit, optionally followed by a parenthetical old measure.
        unit_match = re.match(
            rf"^\s*({UNIT_PATTERN})\b\s*(\([^)]*\))?\s*(.*)$",
            remainder, re.I
        )
        if unit_match:
            unit_token, qualifier, rest = unit_match.groups()
            result["unit"] = UNIT_ALIASES.get(unit_token.casefold(), unit_token.casefold())
            if qualifier:
                result["quantity_note"] = qualifier.strip()
            name = rest.strip()
            # "cups of sugar" -> "sugar"; do not strip "of" in other contexts.
            name = re.sub(r"^of\s+", "", name, flags=re.I)
            result["ingredient_name"] = name.strip(" ,;:-") or original
        else:
            # If no recognized unit, retain the remainder as the ingredient.
            result["ingredient_name"] = remainder.strip(" ,;:-") or original
        return result

    qualitative = QUALITATIVE_PREFIX.match(original)
    if qualitative:
        phrase, name = qualitative.groups()
        result["unit"] = re.sub(r"\s+", " ", phrase.strip().casefold())
        result["ingredient_name"] = name.strip(" ,;:-") or original
        result["quantity_pattern"] = "qualitative"
        return result

    # Common suffix form: "salt to taste".
    suffix = re.match(
        r"^(.*?)\s*,?\s+(to taste|as required|as needed|as desired)$",
        original, re.I
    )
    if suffix and suffix.group(1).strip():
        name, phrase = suffix.groups()
        result["unit"] = phrase.casefold()
        result["ingredient_name"] = name.strip(" ,;:-")
        result["quantity_pattern"] = "qualitative"
    return result

def parse_recipe(member_path: str, raw: bytes) -> dict:
    text = raw.decode("utf-8-sig", errors="replace")
    metadata, body = extract_frontmatter(text)
    title = extract_title(metadata, body, member_path)
    sections = split_sections(body)
    ingredients, instructions, extraction_method = fallback_extract(body, sections)
    description = extract_lists(sections.get("description", []))
    notes = extract_lists(sections.get("notes", []))
    parsed_ingredients = [parse_ingredient(x) for x in ingredients if x.strip()]
    instructions = [
        re.sub(r"^\s*(?:step\s*)?\d+[.)]\s*", "", x, flags=re.I).strip()
        for x in instructions
    ]
    instructions = [x for x in instructions if x and not re.fullmatch(r"(?:step\s*)?\d+", x, re.I)]

    parts = member_path.replace("\\", "/").split("/")
    collection = None
    lower_parts = [p.casefold() for p in parts]
    if "collections" in lower_parts:
        i = lower_parts.index("collections")
        if i + 1 < len(parts):
            collection = parts[i + 1]

    digest = hashlib.sha256(member_path.encode("utf-8")).hexdigest()[:16]
    flags = []
    combined = " ".join([title] + ingredients + instructions).casefold()
    if re.search(r"\b(saltpetre|saltpeter|curing salt|cure|curing|smoke|smoking|preserv\w*)\b", combined):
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
    if extraction_method != "markdown_headings":
        quality.append("fallback_section_extraction_used")

    return {
        "id": f"rec_openarchive_{digest}",
        "slug": re.sub(r"[^a-z0-9]+", "-", norm(title)).strip("-"),
        "title_original": title,
        "title_ar": None,
        "title_fr": None,
        "description_original": " ".join(description) if description else None,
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
        "source_collection": collection,
        "source_path": member_path,
        "source_url": "https://github.com/AdamBouhmad/open-recipe-archive",
        "review_status": "pending_review",
        "import_status": "staging_only",
        "quality_flags": quality,
        "safety_review_flags": flags,
        "raw_metadata": metadata,
        "extraction_method": extraction_method,
    }

def write_csv(path: Path, rows: List[dict], fields: List[str]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

def main() -> int:
    parser = argparse.ArgumentParser(description="Safely stage Open Recipe Archive recipes for Ntaybo.")
    parser.add_argument("--zip", dest="zip_path", default=str(DEFAULT_ZIP))
    parser.add_argument("--sample-limit", type=int, default=0, help="First N valid recipe Markdown files only; 0 = all.")
    parser.add_argument("--max-member-mb", type=float, default=2.0)
    args = parser.parse_args()

    if args.sample_limit < 0 or args.max_member_mb <= 0:
        print("ERROR: --sample-limit must be >= 0 and --max-member-mb must be > 0.")
        return 2
    zip_path = Path(args.zip_path).expanduser()
    if not zip_path.is_absolute():
        zip_path = (Path.cwd() / zip_path).resolve()
    if not zip_path.is_file():
        print(f"ERROR: ZIP file not found: {zip_path}")
        return 2

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print("=" * 76)
    print("NTAYBO OPEN RECIPE ARCHIVE IMPORTER v2")
    print("=" * 76)
    print(f"ZIP: {zip_path}")
    print(f"Output: {OUTPUT_DIR}")
    print("SAFE MODE: live databases will NOT be modified.")
    print("v1 reports are preserved in the original open_recipe_archive folder.")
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
    print(f"Ingredient aliases indexed: {len(lookup):,}")
    print()

    started = time.monotonic()
    staged: List[dict] = []
    unmatched_rows: List[dict] = []
    duplicate_rows: List[dict] = []
    error_rows: List[dict] = []
    stats = Counter()
    collections = Counter()
    title_seen = defaultdict(list)
    total_bytes = 0
    excluded_samples = []

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            all_markdown = [
                info for info in zf.infolist()
                if not info.is_dir()
                and Path(info.filename).suffix.casefold() in SUPPORTED_RECIPE_EXTENSIONS
            ]
            members = [info for info in all_markdown if is_recipe_markdown_path(info.filename)]
            stats["markdown_discovered"] = len(all_markdown)
            stats["markdown_excluded_by_path"] = len(all_markdown) - len(members)
            for info in all_markdown:
                if not is_recipe_markdown_path(info.filename) and len(excluded_samples) < 20:
                    excluded_samples.append(info.filename)
            if args.sample_limit:
                members = members[:args.sample_limit]
            total = len(members)
            print(f"Markdown files discovered:        {stats['markdown_discovered']:,}")
            print(f"Excluded outside recipe folders:  {stats['markdown_excluded_by_path']:,}")
            print(f"Recipe Markdown files selected:   {total:,}")
            print("Stage 1/3: Parsing valid recipe paths...")
            parse_started = time.monotonic()
            max_member = int(args.max_member_mb * 1024 * 1024)

            for idx, info in enumerate(members, 1):
                stats["files_seen"] += 1
                member = info.filename
                if info.file_size > max_member:
                    stats["skipped_too_large"] += 1
                    error_rows.append({"source_path": member, "error": "member_exceeds_size_limit", "size_bytes": info.file_size})
                    progress("Parsing recipe files", idx, total, parse_started)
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
                    collections[recipe.get("source_collection") or "(unknown)"] += 1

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
                                "recipe_id": recipe["id"],
                                "recipe_title": recipe["title_original"],
                                "source_path": member,
                                "ingredient_original": ing["original_text"],
                                "ingredient_name": ing["ingredient_name"],
                            })
                    recipe["ingredient_catalogue_matches"] = mapped
                    recipe["ingredient_catalogue_unmatched"] = len(recipe["ingredients"]) - mapped

                    # A record belongs to exactly one bucket, using this priority.
                    if recipe["safety_review_flags"]:
                        recipe["review_bucket"] = "special_review"
                        stats["special_review"] += 1
                    elif recipe["quality_flags"]:
                        recipe["review_bucket"] = "quality_review"
                        stats["quality_review"] += 1
                    elif recipe["duplicate_status"] != "no_exact_title_match":
                        recipe["review_bucket"] = "duplicate_review"
                        stats["duplicate_review"] += 1
                    else:
                        recipe["review_bucket"] = "standard_review"
                        stats["standard_review"] += 1
                    staged.append(recipe)
                except Exception as exc:
                    stats["parse_errors"] += 1
                    error_rows.append({
                        "source_path": member,
                        "error": f"{type(exc).__name__}: {exc}",
                        "size_bytes": info.file_size,
                    })
                progress("Parsing recipe files", idx, total, parse_started)
    except zipfile.BadZipFile:
        print("ERROR: ZIP is damaged or invalid.")
        return 3
    except Exception as exc:
        print(f"ERROR reading ZIP: {type(exc).__name__}: {exc}")
        return 4

    print()
    print("Stage 2/3: Writing v2 review-only reports...")
    write_started = time.monotonic()
    json_path = OUTPUT_DIR / "archive_recipes_staging_v2.json"
    csv_path = OUTPUT_DIR / "archive_recipes_staging_v2.csv"
    unmatched_path = OUTPUT_DIR / "archive_ingredients_unmatched_v2.csv"
    duplicates_path = OUTPUT_DIR / "archive_duplicate_candidates_v2.csv"
    errors_path = OUTPUT_DIR / "archive_parse_errors_v2.csv"

    json_path.write_text(json.dumps(staged, ensure_ascii=False, indent=2), encoding="utf-8")
    flat_rows = [{
        "id": r["id"], "title": r["title_original"], "collection": r["source_collection"],
        "ingredient_count": len(r["ingredients"]), "instruction_count": len(r["steps"]),
        "mapped_ingredients": r["ingredient_catalogue_matches"],
        "unmatched_ingredients": r["ingredient_catalogue_unmatched"],
        "duplicate_status": r["duplicate_status"], "review_bucket": r["review_bucket"],
        "quality_flags": "|".join(r["quality_flags"]),
        "safety_review_flags": "|".join(r["safety_review_flags"]),
        "extraction_method": r["extraction_method"], "source_path": r["source_path"],
    } for r in staged]
    write_csv(csv_path, flat_rows, [
        "id", "title", "collection", "ingredient_count", "instruction_count",
        "mapped_ingredients", "unmatched_ingredients", "duplicate_status",
        "review_bucket", "quality_flags", "safety_review_flags",
        "extraction_method", "source_path",
    ])
    write_csv(unmatched_path, unmatched_rows, [
        "recipe_id", "recipe_title", "source_path", "ingredient_original", "ingredient_name",
    ])
    write_csv(duplicates_path, duplicate_rows, [
        "title", "source_path", "duplicate_type", "existing_recipe_ids",
    ])
    write_csv(errors_path, error_rows, ["source_path", "error", "size_bytes"])

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "zip_path": str(zip_path),
        "zip_size_bytes": zip_path.stat().st_size,
        "mode": "staging_only_no_live_database_writes",
        "version": 2,
        "sample_limit": args.sample_limit,
        "recipe_path_filter": "collections/<collection>/recipes/*.(md|markdown)",
        "markdown_files_discovered": stats["markdown_discovered"],
        "markdown_files_excluded_outside_recipe_folders": stats["markdown_excluded_by_path"],
        "excluded_markdown_path_examples": excluded_samples,
        "recipe_markdown_files_selected": len(members),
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
        "total_duplicate_candidate_rows": len(duplicate_rows),
        "review_buckets": {
            "standard_review": stats["standard_review"],
            "quality_review": stats["quality_review"],
            "special_review": stats["special_review"],
            "duplicate_review": stats["duplicate_review"],
        },
        "recipes_with_unmatched_ingredients": len({x["recipe_id"] for x in unmatched_rows}),
        "unmatched_ingredient_rows": len(unmatched_rows),
        "collection_counts": dict(collections),
        "output_files": {
            "staging_json": str(json_path),
            "staging_csv": str(csv_path),
            "unmatched_ingredients_csv": str(unmatched_path),
            "duplicate_candidates_csv": str(duplicates_path),
            "parse_errors_csv": str(errors_path),
        },
        "important_limitations": [
            "Path filtering limits input to collections/<collection>/recipes/ Markdown files; verify the archive uses this layout consistently.",
            "Ingredient catalogue mapping remains exact normalized alias matching only.",
            "Duplicate detection remains exact normalized title matching; title matches are candidates, not confirmed duplicate recipes.",
            "The parser retains original ingredient text and does not invent quantities, times, servings, translations, costs, or difficulty.",
            "Embedded-count forms such as juice of 2 lemons are represented as quantity 2, unit lemons, ingredient name lemon juice.",
            "All records remain pending_review and require separate validation/conversion before any live import.",
        ],
    }
    summary_path = OUTPUT_DIR / "archive_import_summary_v2.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    progress("Writing v2 reports", 1, 1, write_started)

    elapsed = time.monotonic() - started
    print()
    print("=" * 76)
    print("ARCHIVE ANALYSIS V2 COMPLETE")
    print("=" * 76)
    print(f"Markdown files discovered:        {stats['markdown_discovered']:,}")
    print(f"Excluded outside recipe folders:  {stats['markdown_excluded_by_path']:,}")
    print(f"Recipe files selected:             {len(members):,}")
    print(f"Recipes parsed into staging:       {len(staged):,}")
    print(f"Existing-title candidates:         {stats['existing_title_matches']:,}")
    print(f"Archive-title candidates:          {stats['archive_title_matches']:,}")
    print(f"Total duplicate candidate rows:    {len(duplicate_rows):,}")
    print(f"Unmatched ingredient rows:         {len(unmatched_rows):,}")
    print(f"Parse errors:                      {stats['parse_errors']:,}")
    print(f"Elapsed time:                      {elapsed:,.1f}s")
    print()
    print("Review buckets (mutually exclusive):")
    for key in ("standard_review", "quality_review", "special_review", "duplicate_review"):
        print(f"  {key}: {stats[key]:,}")
    print()
    print(f"V2 REPORTS: {OUTPUT_DIR}")
    print("No live Ntaybo database files were changed.")
    print("Inspect archive_import_summary_v2.json and samples before any integration.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
