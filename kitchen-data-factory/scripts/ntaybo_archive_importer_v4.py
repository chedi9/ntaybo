#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ntaybo Open Recipe Archive Importer v4 (conservative reviewed alias expansion)
--------------------------------------
Auditable, reproducible, staging-only importer and diagnostic suite for Open Recipe Archive.

Key improvements over v2:
1. Deterministic stratified sampling across all discovered collections (--sample-limit, --seed, --full).
2. Preserves qualitative quantities (e.g., "a pinch", "a dash", "to taste", "a little", "for frying")
   with quantity=None and explicit qualitative_amount / preparation notes without fabricating numbers.
3. Broadened safety screening with separate normalized review flags (alcohol, curing/preservation,
   food handling, hazardous/toxic, historical) and recognition of pre-existing safety flags.
4. Multi-dimensional duplicate candidate detection (exact normalized title, similar title, ingredient
   similarity, instruction similarity, high-confidence content candidate) with pairwise evidence and
   zero automatic merging or deletion.
5. Comprehensive completeness and time validation (0 preserved, None treated as missing, negative or
   non-numeric times rejected, placeholder instructions flagged).
6. Isolated v4 output directory (data/imports/open_recipe_archive_v4) with UTF-8 CSVs, JSON summary,
   manifest, human-readable diagnostic report, and visible terminal progress.
7. Strictly read-only with respect to live Ntaybo database files and v1/v2 outputs.
8. Large runs (--full, or more than 5,000 recipes) use an indexed duplicate scan with a
   strict per-recipe neighbor cap (--max-neighbors) and live progress bars.
9. Per-file progress for all 12 report files; --local-output writes outside OneDrive.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import difflib
import hashlib
import json
import random
import re
import sys
import time
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, NamedTuple, Optional, Sequence, Set, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
DEFAULT_ZIP = SCRIPT_DIR / "open-recipe-archive-main.zip"
RECIPES_PATH = PROJECT_ROOT / "data" / "recipes" / "sample_recipes.json"
INGREDIENTS_PATH = PROJECT_ROOT / "data" / "ingredients" / "tunisian_ingredients_expanded.json"

# Keep v1 and v2 outputs untouched; v4 writes exclusively to its own directory.
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "imports" / "open_recipe_archive_v4"

SUPPORTED_RECIPE_EXTENSIONS = {".md", ".markdown"}
EXCLUDED_FILENAMES = {
    "readme.md", "readme.markdown", "license", "license.md", "license.txt",
    "contributing.md", "changelog.md", "code_of_conduct.md", "security.md",
}
MAX_TOTAL_READ_BYTES = 2 * 1024 * 1024 * 1024  # 2 GiB safety guard

# Home-folder location used by --local-output (outside OneDrive's synced folders)
LOCAL_OUTPUT_DIR = Path.home() / "ntaybo_reports" / "open_recipe_archive_v4"

# Duplicate scan limits (capped mode)
DEFAULT_MAX_NEIGHBORS = 50      # strict ceiling on comparisons started per recipe
CAPPED_MODE_THRESHOLD = 5000    # sampled runs larger than this are capped too
SORTED_TITLE_WINDOW = 5         # adjacent titles in alphabetical order (prefix matches)
TOKEN_WINDOW = 100              # entries read from any one title-token posting list
MAX_INGREDIENT_BUCKET = 120     # ingredients more common than this are not indexed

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
    "one": 1.0, "two": 2.0, "three": 3.0, "four": 4.0, "five": 5.0,
    "six": 6.0, "seven": 7.0, "eight": 8.0, "nine": 9.0, "ten": 10.0,
    "eleven": 11.0, "twelve": 12.0, "half": 0.5, "quarter": 0.25,
    "third": 1.0 / 3.0,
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
    "loaf": "loaf", "loaves": "loaf",
}

# Historical and non-English measures found in the archive
for _canonical, _words in {
    "g": "gr", "dag": "dkg deka deca dekagram dekagrams",
    "dl": "dl dcl deciliter deciliters decilitre decilitres",
    "tbsp": "tablespoonful tablespoonfuls table-spoon table-spoons table-spoonful table-spoonfuls msk",
    "tsp": "teaspoonful teaspoonfuls tea-spoon tea-spoons tea-spoonful tea-spoonfuls",
    "dessertspoon": "dessertspoon dessertspoons dessertspoonful dessertspoonfuls "
                    "dessert-spoon dessert-spoons dessert-spoonful dessert-spoonfuls",
    "spoon": "spoon spoons spoonful spoonfuls kitchen-spoon",
    "cup": "cupful cupfuls", "teacup": "teacup teacups teacupful teacupfuls",
    "wineglass": "wine-glass wine-glasses wineglass wineglasses wineglassful",
    "glass": "glass glasses glassful", "coffee_cup": "kkp",
}.items():
    UNIT_ALIASES.update({_word: _canonical for _word in _words.split()})
UNIT_ALIASES.update({"coffee spoon": "coffee_spoon", "cooking spoon": "spoon"})

SIZE_WORDS_RE = re.compile(
    r"^(?P<size>(?:(?:very|heaping|heaped|level|large|small|great|good|scant|big)\s+)+)"
    r"(?=(?:table|tea|dessert|kitchen|wine|coffee|cooking)?[- ]?(?:spoon|cup|glass))",
    re.IGNORECASE,
)

_COUNT = r"(?:\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten)"
RANGE_RE = re.compile(
    rf"^(?P<low>{_COUNT})(?:\s*-\s*|\s+(?:or|to)\s+)(?P<high>{_COUNT})(?![\d/.])\s+(?P<rest>.+)$",
    re.IGNORECASE,
)

# Spelled-out fractions, longest forms first
WORD_FRACTIONS = [
    (re.compile(pattern, re.IGNORECASE), value) for pattern, value in (
        (r"^one\s+and\s+(?:a|one)[\s-]+half\s+", "1 1/2 "),
        (r"^(?:three[\s-]+quarters|three[\s-]+fourths)(?:\s+of)?(?:\s+an?\b)?\s+", "3/4 "),
        (r"^(?:(?:one|a)[\s-]+)?(?:quarter|fourth)(?:\s+of)?(?:\s+an?\b)?\s+", "1/4 "),
        (r"^(?:(?:one|a)[\s-]+)?half(?:\s+an?\b)?\s+(?!quarter)", "1/2 "),
    )
]

TRAILING_MEASURE_RE = re.compile(
    r"\s*(\(\s*\d[\d.,/ ]*(?:g|gr|gm|grams?|kg|ml|dl|dcl|oz|lbs?)\.?\s*\))", re.IGNORECASE
)

# Preparation words that do not change which ingredient is meant
LEADING_PREP_RE = re.compile(
    r"^(?P<prep>(?:(?:finely|coarsely|roughly|thinly|freshly|well)[\s-]+)?"
    r"(?:chopped|minced|grated|sliced|diced|melted|crushed|ground|blanched|peeled|sifted|"
    r"cooked|toasted|pressed|softened|beaten)(?:\s+and\s+(?:chopped|sifted|peeled|blanched))?)\s+"
    r"(?P<name>\S.*)$",
    re.IGNORECASE,
)
# Phrases where the first word names a different ingredient
PREP_IDENTITY_PHRASES = {"grated bread", "ground sugar", "ground bread"}
GARLIC_CLOVE_RE = re.compile(r"^(?:garlic\s+cloves?|cloves?\s+(?:of\s+)?garlic)$", re.IGNORECASE)

UNIT_PATTERN = "|".join(
    re.escape(x) for x in sorted(UNIT_ALIASES, key=len, reverse=True)
)

# Qualitative phrases that must NEVER be converted into numeric quantities
QUALITATIVE_PREFIX_RE = re.compile(
    r"^(?P<phrase>"
    r"a\s+pinch(?:\s+of)?|pinch(?:\s+of)?|"
    r"a\s+dash(?:\s+of)?|dash(?:\s+of)?|"
    r"a\s+little(?:\s+of)?|little(?:\s+of)?|"
    r"a\s+few|few|some|"
    r"a\s+splash(?:\s+of)?|splash(?:\s+of)?|"
    r"a\s+drizzle(?:\s+of)?|drizzle(?:\s+of)?|"
    r"a\s+handful(?:\s+of)?|handful(?:\s+of)?|"
    r"a\s+drop(?:\s+of)?|few\s+drops(?:\s+of)?|"
    r"to\s+taste|as\s+required|as\s+needed|as\s+desired|"
    r"quant\.?\s*suff\.?|quantity\s+sufficient|"
    r"for\s+frying|for\s+serving|for\s+garnish|for\s+dusting|for\s+greasing"
    r")\b\s*(?P<rest>.*)$",
    re.IGNORECASE,
)

QUALITATIVE_SUFFIX_RE = re.compile(
    r"^(?P<item>.+?)\s*(?:,|\s-\s|\s+)\s*(?P<phrase>"
    r"to\s+taste|as\s+required|as\s+needed|as\s+desired|"
    r"for\s+frying|for\s+serving|for\s+garnish|optional"
    r")\s*$",
    re.IGNORECASE,
)

PREP_NOTE_SPLIT_RE = re.compile(
    r"^(?P<name>[^,;]+?)\s*,\s*(?P<prep>(?:finely\s+|roughly\s+|thinly\s+|freshly\s+)?"
    r"(?:chopped|diced|sliced|minced|grated|peeled|crushed|melted|softened|beaten|sifted|"
    r"warmed|cooled|drained|rinsed|halved|quartered|trimmed|seeded|cored|julienned|shredded).*)$",
    re.IGNORECASE,
)

PLACEHOLDER_INSTRUCTION_RE = re.compile(
    r"^(?:step\s*\d+|todo|tbd|instructions?\s*here|add\s+instructions?|n/?a|\.{2,}|-+)$",
    re.IGNORECASE,
)

# Safety screening patterns (review triggers only, never auto-rejections)
SAFETY_RULES: Dict[str, re.Pattern[str]] = {
    "contains_or_mentions_alcohol": re.compile(
        r"\b(?:absinthe|alcohol|ale|beer|brandy|champagne|cider|claret|cognac|"
        r"gin|kirsch|liqueur|madeira|marsala|mead|perry|port(?:\s+wine)?|"
        r"prosecco|rum|sake|sherry|stout|vermouth|vodka|whisky|whiskey|wine)\b",
        re.IGNORECASE,
    ),
    "historical_preservation_or_curing_review": re.compile(
        r"\b(?:saltpetre|saltpeter|curing\s+salt|prague\s+powder|instacure|"
        r"sodium\s+nitrite|sodium\s+nitrate|cure|curing|cured|smoke|smoking|"
        r"preservation|preserving|preserve[sd]?|bottling|bottle\s+for\s+winter|"
        r"pickling|pickled|brining|brine|canning|water\s+bath|jam|marmalade|confit)\b",
        re.IGNORECASE,
    ),
    "special_food_handling_review": re.compile(
        r"\b(?:raw\s+egg|uncooked\s+egg|raw\s+yolk|raw\s+white|raw\s+meat|"
        r"uncooked\s+meat|raw\s+pork|raw\s+chicken|raw\s+fish|steak\s+tartare|"
        r"unpasteurized|unpasteurised|botulism|room\s+temperature\s+overnight)\b",
        re.IGNORECASE,
    ),
    "potentially_toxic_or_hazardous_ingredient_review": re.compile(
        r"\b(?:bitter\s+almond|peach\s+pit|apricot\s+kernel|raw\s+elderberr\w*|"
        r"rhubarb\s+leaves?|pennyroyal|tansy|wormwood|sassafras|pokeweed|"
        r"nutmeg\s+(?:whole|ounce|oz|tablespoon|tbsp)|alum|borax|lye|quicklime)\b",
        re.IGNORECASE,
    ),
    "historical_recipe_review": re.compile(
        r"\b(?:decagram|decagrams|gill|gills|quartern|pennyworth|farthing|"
        r"bushel|peck|firkin|hogshead|hartshorn|isinglass|saleratus|pearlash|"
        r"cochineal|verjuice|suet|calf'?s\s+head|ox\s+cheek|sheep'?s\s+trotter)\b",
        re.IGNORECASE,
    ),
}

FLAG_ALIASES = {
    "alcohol": "contains_or_mentions_alcohol",
    "contains_alcohol": "contains_or_mentions_alcohol",
    "contains_or_mentions_alcohol": "contains_or_mentions_alcohol",
    "preservation": "historical_preservation_or_curing_review",
    "curing": "historical_preservation_or_curing_review",
    "historical_preservation_or_curing_review": "historical_preservation_or_curing_review",
    "food_handling": "special_food_handling_review",
    "special_food_handling_review": "special_food_handling_review",
    "toxic": "potentially_toxic_or_hazardous_ingredient_review",
    "hazardous": "potentially_toxic_or_hazardous_ingredient_review",
    "potentially_toxic_or_hazardous_ingredient_review": "potentially_toxic_or_hazardous_ingredient_review",
    "historical": "historical_recipe_review",
    "historical_recipe_review": "historical_recipe_review",
}


# ---------------------------------------------------------------------------
# Progress Indicator
# ---------------------------------------------------------------------------

class StageProgress:
    """Periodic terminal progress indicator with stage, counts, %, elapsed, and ETA."""

    def __init__(self, stage_label: str, total: int, width: int = 24, min_interval: float = 0.15):
        self.stage_label = stage_label
        self.total = max(0, total)
        self.width = width
        self.min_interval = min_interval
        self.started = time.monotonic()
        self.last_draw = 0.0

    @staticmethod
    def _fmt_duration(seconds: float) -> str:
        secs = max(0, int(round(seconds)))
        mins, rem = divmod(secs, 60)
        hrs, mins = divmod(mins, 60)
        if hrs > 0:
            return f"{hrs:02d}:{mins:02d}:{rem:02d}"
        return f"{mins:02d}:{rem:02d}"

    def update(self, current: int, force: bool = False) -> None:
        if self.total <= 0:
            return
        now = time.monotonic()
        if not force and current < self.total and (now - self.last_draw) < self.min_interval:
            return
        self.last_draw = now
        ratio = min(1.0, max(0.0, current / self.total))
        filled = int(self.width * ratio)
        bar = "#" * filled + "-" * (self.width - filled)
        elapsed = now - self.started
        rate = current / elapsed if elapsed > 0 and current > 0 else 0.0
        eta = (self.total - current) / rate if rate > 0 else 0.0
        line = (
            f"\r[{bar}] {ratio * 100:5.1f}% | {current:,}/{self.total:,} | "
            f"Elapsed {self._fmt_duration(elapsed)} | ETA {self._fmt_duration(eta)}"
        )
        print(line.ljust(95), end="", flush=True)
        if current >= self.total:
            print()


# ---------------------------------------------------------------------------
# Normalization, Loading & Safety Flag Helpers
# ---------------------------------------------------------------------------

def normalize_text(value: Any) -> str:
    text = str(value or "").casefold().strip()
    text = text.replace("&", " and ")
    text = re.sub(r"['’`´]", "", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def normalize_flag_name(flag: Any) -> str:
    key = normalize_text(flag).replace(" ", "_")
    return FLAG_ALIASES.get(key, key)


def parse_serialized_list(raw_val: Any) -> Tuple[List[str], Optional[str]]:
    """
    Safely decodes JSON lists, Python-style list strings, pipe/semicolon-delimited
    strings, empty values, or nulls without crashing. Returns (items, error_note).
    """
    if raw_val is None:
        return [], None
    if isinstance(raw_val, list):
        return [str(x).strip() for x in raw_val if str(x).strip()], None
    text = str(raw_val).strip()
    if not text or text.lower() in {"null", "none", "[]", "nan"}:
        return [], None
    if text.startswith("[") and text.endswith("]"):
        try:
            loaded = json.loads(text)
            if isinstance(loaded, list):
                return [str(x).strip() for x in loaded if str(x).strip()], None
        except Exception:
            # Handle Python-style single-quoted list strings safely without eval()
            inner = text[1:-1].strip()
            if not inner:
                return [], None
            parts = [p.strip().strip("'\"") for p in inner.split(",")]
            cleaned = [p for p in parts if p]
            if cleaned:
                return cleaned, None
            return [], f"malformed_list_literal: {text[:120]}"
    sep = "|" if "|" in text else (";" if ";" in text else None)
    if sep:
        return [p.strip() for p in text.split(sep) if p.strip()], None
    return [text], None


def load_json_list(path: Path, label: str) -> List[dict]:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        print(f"WARNING: Could not read {label} JSON ({path}): {exc}")
        return []
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict):
        for key in ("recipes", "ingredients", "data", "items"):
            if isinstance(data.get(key), list):
                return [x for x in data[key] if isinstance(x, dict)]
    return []


def build_ingredient_lookup(ingredients: Sequence[dict]) -> Dict[str, dict]:
    lookup: Dict[str, dict] = {}
    for item in ingredients:
        names = [
            item.get("canonical_name"),
            item.get("name_en"),
            item.get("name_fr"),
            item.get("name_ar"),
            item.get("name"),
        ]
        aliases = item.get("aliases") or []
        if isinstance(aliases, str):
            aliases, _ = parse_serialized_list(aliases)
        if isinstance(aliases, list):
            names.extend(aliases)
        for name in names:
            key = normalize_text(name)
            if key and key not in lookup:
                lookup[key] = item

    # Conservative, reviewed English vocabulary additions for historical recipes.
    # Keep these in v4 instead of changing the v3 baseline or canonical catalogue.
    v4_synonyms = {
        "orange_blossom_water": ("orange flower water",),
        "rice": ("boiled rice",),
        "sugar": ("refined sugar",),
        "powdered_sugar": ("sugar powder", "powder sugar"),
        "mace": ("nutmeg flower", "powdered mace"),
        "crayfish": ("crayfish tails",),
        "chicken": ("chicken meat", "hen", "hens"),
        "tomato": ("ordinary tomato", "ordinary tomatoes"),
        "cumin": ("cumin seed", "cumin seeds"),
        "beef": ("roast beef",),
        # Common historical spelling variants and established regional names.
        "shallot": ("shalot", "shalots"),
        "turmeric": ("tumeric",),
        "vinegar": ("vinagre", "vinaigre"),
        "horseradish": ("horse radish",),
        "sugar": ("castor sugar", "caster sugar"),
        "coriander": ("coriander seed", "coriander seeds"),
        "salt": ("sal",),
    }
    by_canonical = {item.get("canonical_name"): item for item in ingredients}
    for canonical_name, aliases in v4_synonyms.items():
        item = by_canonical.get(canonical_name)
        if item is None:
            continue
        for alias in aliases:
            key = normalize_text(alias)
            existing = lookup.get(key)
            if existing is not None and existing.get("id") != item.get("id"):
                raise ValueError(
                    f"v4 synonym collision for {alias!r}: "
                    f"{existing.get('canonical_name')} vs {canonical_name}"
                )
            lookup[key] = item
    return lookup


# ---------------------------------------------------------------------------
# Ingredient phrase resolution (runs after the exact alias lookup fails)
# ---------------------------------------------------------------------------
# Tiers, first hit wins; deterministic and never guesses between candidates:
#   1. exact alias                               -> mapped_exact_alias
#   2. normalized variant (plurals, leading counts / measure / state words,
#      trailing prep words, "yolks|juice|zest of X", "... the size of an egg")
#                                               -> mapped_normalized_variant
#   3. alternatives "X or Y": first option only  -> mapped_first_alternative
#   4. compounds "X and Y" / "X, Y": every part must resolve and each becomes its
#      own row                                   -> mapped_compound_part
# Only words that do not change WHAT the ingredient is get stripped. Colour/type/
# heat words (white, red, sweet, sour, hot, dried, ground, ...) are never stripped:
# "sweet potatoes" must not become "potatoes", "hot pepper" must not become "pepper".
_LEAD_STRIP = frozenset("""
and of the a an some each about approximately scant
one two three four five six seven eight nine ten twelve half quarter couple few dozen
pinch dash blade pottle quart pint gill drachm dram cupful cup cups handful glass spoonful spoonfuls
tablespoon tablespoons teaspoon teaspoons pound pounds ounce ounces lb lbs oz kg g gram grams
litre litres liter liters ml dl slice slices piece pieces bunch bouquet sprig sprigs thickening
tsk msk krm hg loth lot cuartillo cuartillos part parts grain grains sheet sheets head heads
good best fresh ripe large small medium big whole raw pure
beaten boiling cold warm lukewarm dissolved rasped grated chopped minced sifted melted softened
coarse fine boiled cooked roasted ordinary
""".split())
_TRAIL_STRIP = frozenset("""
optional beaten melted softened sifted chopped minced grated sliced diced peeled stiffly separately
finely roughly divided slices pieces grams gram kg g ml ounces pounds cups tablespoons teaspoons
""".split())
_CLAUSE_MARKERS = (
    " the size of ", " size of ", " as large as ", " weighing ", " dissolved in ", " for ", " plus ",
    " per ", " to taste", " about ", " cut into ", " cut in ", " mixed with ",
)
_PART_KINDS = "yolks?|whites?|juice|zest|peel|rind|pulp"
_PART_OF_RE = re.compile(
    r"^(?:the\s+)?(?:(?:beaten|whole|raw)\s+)?(?P<kinds>(?:%s)(?:\s+and\s+(?:%s))*)\s+of\s+(?P<rest>.+)$"
    % (_PART_KINDS, _PART_KINDS)
)
# "orange and lemon peel" / "lemon or orange peel": the last part's noun belongs to every part.
_SHARED_TAIL_WORDS = frozenset("peel zest rind".split())
# "white or red wine": a lone colour/quality word takes the noun of the last part.
_ADJ_WORDS = frozenset("white red green black brown yellow rose sweet dry light dark".split())
_SPLIT_COMPOUND_RE = re.compile(r"\s*(?:,|;|&|/|\band\b)\s*")
_SPLIT_ALT_RE = re.compile(r"\s+or\s+")


class Component(NamedTuple):
    item: dict
    status: str
    part: str            # the (normalized) text this component was resolved from
    note: Optional[str]  # audit note for alternatives / compounds


def _number_token(token: str) -> bool:
    return bool(re.fullmatch(r"\d+(?:\s*/\s*\d+)?|\d*\.\d+", token))


def _plural_variants(key: str) -> List[str]:
    variants = [key, key + "s", key + "es"]
    if key.endswith("ies") and len(key) > 4:
        variants.append(key[:-3] + "y")
    if key.endswith("es") and len(key) > 3:
        variants.append(key[:-2])
    if key.endswith("s") and len(key) > 3:
        variants.append(key[:-1])
    if key.endswith("y") and len(key) > 3:
        variants.append(key[:-1] + "ies")
    return variants


_COUNT_WORDS = frozenset("""
one two three four five six seven eight nine ten twelve half quarter couple few dozen
""".split())


def _is_count(token: str) -> bool:
    return token in _COUNT_WORDS or _number_token(token)


def _strip_leading(tokens: List[str]) -> List[str]:
    """Successive forms with leading counts/measure/state words removed (least stripped first).

    "or" is only dropped inside a count range ("one or two lemons"), never otherwise, so
    alternatives like "butter or lard" are untouched here.
    """
    out: List[str] = []
    t = list(tokens)
    previous = ""
    while len(t) > 1 and (
        t[0] in _LEAD_STRIP or _number_token(t[0]) or (t[0] == "or" and _is_count(previous))
    ):
        previous = t[0]
        t = t[1:]
        out.append(" ".join(t))
    return out


def _strip_trailing(tokens: List[str]) -> str:
    t = list(tokens)
    while len(t) > 1 and t[-1] in _TRAIL_STRIP:
        t = t[:-1]
    return " ".join(t)


def _clause_cut(name: str) -> str:
    cut = len(name)
    for marker in _CLAUSE_MARKERS:
        i = name.find(marker)
        if 0 < i < cut:
            cut = i
    return name[:cut].strip()


def _variant_keys(norm_name: str) -> List[str]:
    """Ordered lookup keys for tier 2: plainest (least stripped) first."""
    keys: List[str] = []
    seen = set()

    def push(key: str) -> None:
        if key and key not in seen:
            seen.add(key)
            keys.append(key)

    bases = [norm_name]
    for candidate in (_clause_cut(norm_name),):
        if candidate and candidate not in bases:
            bases.append(candidate)
    for base in list(bases):
        trailing = _strip_trailing(base.split())
        if trailing not in bases:
            bases.append(trailing)

    for base in bases:
        push(base)
        for stripped in _strip_leading(base.split()):
            push(stripped)

    for base in bases:
        part = _PART_OF_RE.match(base)
        if not part:
            continue
        kinds = re.findall(_PART_KINDS, part.group("kinds"))
        rest_tokens = part.group("rest").split()
        rests = [" ".join(rest_tokens)] + _strip_leading(rest_tokens)
        rest_has_egg = any(tok in ("egg", "eggs") for tok in rest_tokens)
        if len(kinds) == 1:
            kind = kinds[0].rstrip("s") if kinds[0] in ("yolks", "whites") else kinds[0]
            if kind in ("yolk", "white") and rest_has_egg:
                push("egg " + kind)
                push("egg " + kind + "s")
            else:
                for rest in rests:
                    for variant in _plural_variants(rest):
                        push(variant + " " + kind)
        elif kinds and all(k.rstrip("s") in ("yolk", "white") for k in kinds) and rest_has_egg:
            push("eggs")
            push("egg")
        for rest in rests:
            push(rest)

    tokens = norm_name.split()
    has_egg = "egg" in tokens or "eggs" in tokens
    yolk = "yolk" in tokens or "yolks" in tokens
    white = "white" in tokens or "whites" in tokens
    trimmed = _strip_trailing(tokens).split()
    if has_egg or trimmed in (["yolk"], ["yolks"], ["whites"]):
        if yolk and not white:
            push("egg yolk")
            push("egg yolks")
        elif white and not yolk:
            push("egg white")
            push("egg whites")
        elif yolk and white:
            push("eggs")
            push("egg")
    return keys


def resolve_ingredient_name(norm_name: str, lookup: Dict[str, dict]) -> Tuple[Optional[dict], str]:
    """Single-ingredient resolution (tiers 1-2). Returns (catalogue item or None, status)."""
    if not norm_name:
        return None, "unmatched"
    exact = lookup.get(norm_name)
    if exact:
        return exact, "mapped_exact_alias"
    for key in _variant_keys(norm_name):
        for variant in _plural_variants(key):
            hit = lookup.get(variant)
            if hit:
                return hit, "mapped_normalized_variant"
    return None, "unmatched"


def _share_noun(parts: List[str]) -> Optional[List[str]]:
    """Give every part the shared noun of the last part ('orange','lemon peel' -> 'orange peel',
    'lemon peel'; 'white','red wine' -> 'white wine','red wine'). None if nothing is shared."""
    norms = [normalize_text(p) for p in parts]
    if any(not n for n in norms):
        return None
    tail = norms[-1].split()[-1]
    expanded: List[str] = []
    for n in norms:
        toks = n.split()
        if toks[-1] == tail:
            expanded.append(n)
        elif tail in _SHARED_TAIL_WORDS or (len(toks) == 1 and toks[0] in _ADJ_WORDS and len(norms[-1].split()) > 1):
            expanded.append(n + " " + tail)
        else:
            expanded.append(n)
    return expanded if expanded != norms else None


def resolve_ingredient_phrase(
    raw_name: str, lookup: Dict[str, dict], cache: Optional[Dict[str, List[Component]]] = None,
) -> List[Component]:
    """Resolve a parsed ingredient name into 0, 1 or several catalogue components.

    [] = unmatched; one component = normal/alternative; several = compound line to be
    emitted as separate rows. Pass a dict as `cache` to memoise repeated names.
    """
    text = str(raw_name or "").casefold().strip()
    if cache is not None and text in cache:
        return cache[text]
    result: List[Component] = []
    norm = normalize_text(text)
    if norm:
        item, status = resolve_ingredient_name(norm, lookup)
        if item:
            result = [Component(item, status, norm, None)]
        else:
            alts = [p for p in _SPLIT_ALT_RE.split(text) if p.strip()]
            if 2 <= len(alts) <= 4:
                # Only the FIRST alternative counts: if it does not resolve, the line stays
                # unmatched rather than silently promoting a later option to the main ingredient.
                alt_norm = normalize_text(alts[0])
                shared = _share_noun(alts)
                if shared is not None:
                    alt_norm = shared[0]  # shared noun is part of the first option, resolve that or nothing
                alt_item, _ = resolve_ingredient_name(alt_norm, lookup)
                if alt_item:
                    result = [Component(alt_item, "mapped_first_alternative", alt_norm,
                                        "alternatives: " + " | ".join(a.strip() for a in alts))]
            if not result:
                parts = [p for p in _SPLIT_COMPOUND_RE.split(text) if p.strip()]
                if 2 <= len(parts) <= 6:
                    comps: List[Component] = []
                    # A part that starts with a count ("garlic, one clove") is a quantity fragment,
                    # not an ingredient: do not split such lines.
                    fragment = any(
                        (normalize_text(p).split()[:1] or [""])[0] in _COUNT_WORDS
                        or _number_token((normalize_text(p).split()[:1] or [""])[0])
                        for p in parts
                    )
                    shared_parts = _share_noun(parts)
                    texts = shared_parts if shared_parts is not None else parts
                    for part in ([] if fragment else texts):
                        part_norm = normalize_text(part)
                        part_item, _ = resolve_ingredient_name(part_norm, lookup)
                        if not part_item:
                            comps = []
                            break
                        comps.append(Component(part_item, "mapped_compound_part", part_norm,
                                               "compound line: " + text))
                    result = comps
    if cache is not None:
        cache[text] = result
    return result


# ---------------------------------------------------------------------------
# ZIP Path Filtering & Stratified Sampling
# ---------------------------------------------------------------------------

def extract_collection_from_path(member_path: str) -> Optional[str]:
    """
    Validates that a ZIP member is an eligible recipe Markdown file under:
      collections/<collection-name>/recipes/<recipe>.md
    Excludes README, LICENSE, documentation, and non-recipe folders.
    """
    parts = [p for p in member_path.replace("\\", "/").split("/") if p]
    if len(parts) < 4:
        return None
    lower = [p.casefold() for p in parts]
    filename_lower = lower[-1]
    if filename_lower in EXCLUDED_FILENAMES or filename_lower.startswith("readme"):
        return None
    if Path(filename_lower).suffix not in SUPPORTED_RECIPE_EXTENSIONS:
        return None
    try:
        idx = lower.index("collections")
    except ValueError:
        return None
    if idx + 3 >= len(parts):
        return None
    if lower[idx + 2] != "recipes":
        return None
    collection_name = parts[idx + 1].strip()
    return collection_name or None


def discover_eligible_members(zf: zipfile.ZipFile) -> Tuple[Dict[str, List[zipfile.ZipInfo]], Dict[str, Any]]:
    """
    Scans ZIP entries once, deduplicating identical normalized archive paths and
    grouping eligible recipe Markdown files by collection.
    """
    all_entries = [info for info in zf.infolist() if not info.is_dir()]
    markdown_entries = [
        info for info in all_entries
        if Path(info.filename).suffix.casefold() in SUPPORTED_RECIPE_EXTENSIONS
    ]

    by_collection: Dict[str, List[zipfile.ZipInfo]] = defaultdict(list)
    seen_paths: Set[str] = set()
    excluded_examples: List[str] = []
    duplicate_zip_paths = 0
    eligible_count = 0

    for info in all_entries:
        norm_path = "/".join(p for p in info.filename.replace("\\", "/").split("/") if p)
        if norm_path in seen_paths:
            duplicate_zip_paths += 1
            continue
        seen_paths.add(norm_path)

        col = extract_collection_from_path(norm_path)
        if col is not None:
            by_collection[col].append(info)
            eligible_count += 1
        elif Path(norm_path).suffix.casefold() in SUPPORTED_RECIPE_EXTENSIONS:
            if len(excluded_examples) < 25:
                excluded_examples.append(norm_path)

    # Sort members deterministically inside each collection before sampling
    for col in by_collection:
        by_collection[col].sort(key=lambda i: i.filename)

    inventory = {
        "total_zip_entries": len(all_entries),
        "total_markdown_files": len(markdown_entries),
        "eligible_recipe_files": eligible_count,
        "excluded_markdown_files": len(markdown_entries) - eligible_count,
        "duplicate_zip_paths_skipped": duplicate_zip_paths,
        "collections_discovered": len(by_collection),
        "excluded_markdown_examples": excluded_examples,
    }
    return dict(sorted(by_collection.items())), inventory


def stratified_sample_members(
    by_collection: Dict[str, List[zipfile.ZipInfo]],
    sample_limit: int = 620,
    seed: int = 42,
    full: bool = False,
) -> Tuple[List[zipfile.ZipInfo], Dict[str, Any]]:
    """
    Deterministic stratified sampling across all collections:
    - If full=True or sample_limit <= 0: returns all eligible recipes.
    - Otherwise guarantees coverage across every collection when sample_limit >= num_collections,
      distributes remaining quota proportionally to collection size, caps at available recipes,
      and shuffles reproducibly with `seed`.
    """
    collections = sorted(by_collection.keys())
    num_collections = len(collections)
    total_available = sum(len(v) for v in by_collection.values())

    if num_collections == 0 or total_available == 0:
        return [], {
            "strategy": "full" if full else "stratified_proportional",
            "seed": seed,
            "requested_sample_limit": sample_limit,
            "collections_discovered": num_collections,
            "collections_represented": 0,
            "coverage_percentage": 0.0,
            "per_collection": {},
        }

    if full or sample_limit <= 0 or sample_limit >= total_available:
        selected: List[zipfile.ZipInfo] = []
        per_col_report: Dict[str, Dict[str, Any]] = {}
        for col in collections:
            items = list(by_collection[col])
            selected.extend(items)
            per_col_report[col] = {
                "available": len(items),
                "selected": len(items),
                "selection_rate_pct": 100.0 if items else 0.0,
            }
        return selected, {
            "strategy": "full",
            "seed": seed,
            "requested_sample_limit": sample_limit,
            "collections_discovered": num_collections,
            "collections_represented": num_collections,
            "coverage_percentage": 100.0,
            "per_collection": per_col_report,
        }

    rng = random.Random(seed)
    shuffled_pools: Dict[str, List[zipfile.ZipInfo]] = {}
    for col in collections:
        pool = list(by_collection[col])
        rng.shuffle(pool)
        shuffled_pools[col] = pool

    # Step 1: Guarantee at least 1 recipe per collection when sample_limit >= num_collections
    quotas: Dict[str, int] = {col: 0 for col in collections}
    remaining = sample_limit
    if sample_limit >= num_collections:
        for col in collections:
            if shuffled_pools[col]:
                quotas[col] = 1
                remaining -= 1

    # Step 2: Distribute remaining slots proportionally to available pool capacity
    while remaining > 0:
        eligible_cols = [c for c in collections if quotas[c] < len(shuffled_pools[c])]
        if not eligible_cols:
            break
        eligible_capacity = sum(len(shuffled_pools[c]) - quotas[c] for c in eligible_cols)
        if eligible_capacity <= 0:
            break

        allocated_this_round = 0
        remainders: List[Tuple[float, str]] = []
        for col in eligible_cols:
            cap = len(shuffled_pools[col]) - quotas[col]
            exact = remaining * (cap / eligible_capacity)
            whole = min(cap, int(exact))
            quotas[col] += whole
            allocated_this_round += whole
            remainders.append((exact - whole, col))

        remaining -= allocated_this_round
        if remaining > 0:
            # Largest remainder tie-break (deterministic by collection name)
            remainders.sort(key=lambda item: (-item[0], item[1]))
            for _, col in remainders:
                if remaining <= 0:
                    break
                if quotas[col] < len(shuffled_pools[col]):
                    quotas[col] += 1
                    remaining -= 1

    selected = []
    per_col_report = {}
    represented = 0
    for col in collections:
        take = quotas[col]
        chosen = shuffled_pools[col][:take]
        selected.extend(chosen)
        if take > 0:
            represented += 1
        avail = len(by_collection[col])
        per_col_report[col] = {
            "available": avail,
            "selected": take,
            "selection_rate_pct": round((take / avail * 100.0) if avail else 0.0, 2),
        }

    coverage_pct = round((represented / num_collections * 100.0) if num_collections else 0.0, 2)
    return selected, {
        "strategy": "stratified_proportional",
        "seed": seed,
        "requested_sample_limit": sample_limit,
        "collections_discovered": num_collections,
        "collections_represented": represented,
        "coverage_percentage": coverage_pct,
        "per_collection": per_col_report,
    }


# ---------------------------------------------------------------------------
# Markdown & Time Parsing
# ---------------------------------------------------------------------------

def clean_markdown_line(line: str) -> str:
    line = line.strip()
    line = re.sub(r"^\s{0,3}(?:[-*+•]\s+|\d+[.)]\s+|>\s*)", "", line)
    line = re.sub(r"\s+", " ", line)
    return line.strip(" \t")


def heading_name(line: str) -> Optional[str]:
    m = re.match(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$", line)
    return normalize_text(m.group(1).strip(" :")) if m else None


def extract_frontmatter(text: str) -> Tuple[Dict[str, str], str]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    metadata: Dict[str, str] = {}
    if lines and lines[0].strip() == "---":
        end = next(
            (i for i in range(1, min(len(lines), 100)) if lines[i].strip() in {"---", "..."}),
            None,
        )
        if end is not None:
            for line in lines[1:end]:
                m = re.match(r"^\s*([A-Za-z0-9_-]+)\s*:\s*(.*?)\s*$", line)
                if m:
                    metadata[m.group(1).casefold()] = m.group(2).strip().strip('"').strip("'")
            lines = lines[end + 1 :]
    return metadata, "\n".join(lines)


def extract_title(metadata: Dict[str, str], body: str, member_path: str) -> str:
    for key in ("title", "name", "recipe"):
        if metadata.get(key):
            return metadata[key].strip()
    for line in body.splitlines():
        m = re.match(r"^\s{0,3}#\s+(.+?)\s*#*\s*$", line)
        if m and m.group(1).strip():
            return m.group(1).strip().strip('"')
    for line in body.splitlines()[:15]:
        m = re.match(r"^\s*title\s*:\s*[\"']?(.*?)[\"']?\s*$", line, re.I)
        if m and m.group(1).strip():
            return m.group(1).strip()
    stem = Path(member_path).stem
    return re.sub(r"[-_]+", " ", stem).strip().title()


def split_sections(body: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = defaultdict(list)
    aliases = {
        section: {normalize_text(x) for x in values}
        for section, values in SECTION_ALIASES.items()
    }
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


def parse_time_minutes(raw_val: Any) -> Tuple[Optional[float], Optional[str]]:
    """
    Validates cooking/prep times per data integrity rules:
    - Zero (0) is preserved as valid (0.0).
    - None / blank is treated as missing (None, None).
    - Negative or non-numeric strings are rejected and flagged.
    """
    if raw_val is None:
        return None, None
    text = str(raw_val).strip()
    if not text:
        return None, None
    # Strip trailing 'min'/'mins'/'minutes' if present
    cleaned = re.sub(r"\s*(?:minutes?|mins?)\s*$", "", text, flags=re.IGNORECASE).strip()
    try:
        val = float(cleaned)
    except ValueError:
        return None, f"invalid_non_numeric_time:{text}"
    if val < 0:
        return None, f"invalid_negative_time:{text}"
    return val, None


def looks_like_ingredient(line: str) -> bool:
    s = clean_markdown_line(line)
    if not s or len(s) > 240 or len(s.split()) > 32:
        return False
    if PLACEHOLDER_INSTRUCTION_RE.match(s):
        return False
    if re.search(r"\b(preheat|bake for|stir until|serve hot|cook until|mix well)\b", s, re.I):
        return False
    return True


def extract_lists(lines: Sequence[str]) -> List[str]:
    result: List[str] = []
    for line in lines:
        s = clean_markdown_line(line)
        if not s or s.startswith("<!--"):
            continue
        if re.match(r"^(?:yield|serves|prep(?:aration)? time|cook(?:ing)? time)\s*:", s, re.I):
            continue
        result.append(s)
    return result


def extract_recipe_sections(body: str, sections: Dict[str, List[str]]) -> Tuple[List[str], List[str], str]:
    ingredients = extract_lists(sections.get("ingredients", []))
    instructions = extract_lists(sections.get("instructions", []))
    extraction_method = "markdown_headings" if (ingredients or instructions) else "fallback"
    if ingredients and instructions:
        return list(dict.fromkeys(ingredients)), list(dict.fromkeys(instructions)), extraction_method

    lines = [x.strip() for x in body.splitlines() if x.strip()]
    mode = None
    for line in lines:
        label = normalize_text(re.sub(r"[*_:#]", "", line))
        if label in {normalize_text(x) for x in SECTION_ALIASES["ingredients"]}:
            mode = "ingredients"
            continue
        if label in {normalize_text(x) for x in SECTION_ALIASES["instructions"]}:
            mode = "instructions"
            continue
        cleaned = clean_markdown_line(line)
        if mode == "ingredients" and looks_like_ingredient(cleaned):
            ingredients.append(cleaned)
        elif mode == "instructions" and len(cleaned) > 8:
            instructions.append(cleaned)

    if not ingredients or not instructions:
        candidates = [clean_markdown_line(x) for x in lines]
        candidates = [x for x in candidates if x and not x.startswith("#")]
        if not ingredients:
            ingredients = [
                x for x in candidates
                if looks_like_ingredient(x) and not re.match(r"^\d+[.)]", x)
            ]
        if not instructions:
            verb = (
                r"\b(add|mix|put|place|stir|cook|bake|boil|fry|serve|heat|pour|beat|"
                r"fold|remove|cut|wash|grind|season|leave|allow|cover|preheat)\b"
            )
            instructions = [x for x in candidates if len(x) > 35 and re.search(verb, x, re.I)]
    return list(dict.fromkeys(ingredients)), list(dict.fromkeys(instructions)), extraction_method


# ---------------------------------------------------------------------------
# Qualitative-Aware Ingredient Parser
# ---------------------------------------------------------------------------

def _split_prep_note(name: str) -> Tuple[str, Optional[str]]:
    m = PREP_NOTE_SPLIT_RE.match(name.strip())
    if m:
        return m.group("name").strip(), m.group("prep").strip()
    return name.strip(), None


def parse_number_prefix(text: str) -> Tuple[Optional[float], str]:
    raw = text.strip()
    for char, replacement in FRACTION_CHARS.items():
        raw = raw.replace(char, " " + replacement)
    raw = raw.strip()
    raw = re.sub(r"^about\s+", "", raw, flags=re.I)
    for pattern, value in WORD_FRACTIONS:
        raw, replaced = pattern.subn(value, raw)
        if replaced:
            break

    for pattern in (
        r"^(\d+)\s+(\d+)\s*/\s*(\d+)\b\s*(.*)$",
        r"^(\d+)\s*[- ]\s*(\d+)\s*/\s*(\d+)\b\s*(.*)$",
    ):
        m = re.match(pattern, raw)
        if m and int(m.group(3)) != 0:
            return int(m.group(1)) + int(m.group(2)) / int(m.group(3)), m.group(4).strip()

    m = re.match(r"^(\d+)\s*/\s*(\d+)\b\s*(.*)$", raw)
    if m and int(m.group(2)) != 0:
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
            if second in UNIT_ALIASES or SIZE_WORDS_RE.match(" ".join(words[1:])):
                return 1.0, " ".join(words[1:]).strip()

    return None, text.strip()


def parse_ingredient(line: str) -> Dict[str, Any]:
    """Parses a line, then tidies preparation words and garlic cloves out of the name."""
    result = _parse_ingredient_core(line)
    name = result["ingredient_name"]
    lead = LEADING_PREP_RE.match(name)
    if lead and name.casefold() not in PREP_IDENTITY_PHRASES:
        name = lead.group("name")
        notes = [lead.group("prep"), result["preparation_note"]]
        result["preparation_note"] = "; ".join(n for n in notes if n)
    if GARLIC_CLOVE_RE.match(name):
        name = "garlic"
        result["unit"] = result["unit"] or "clove"
    result["ingredient_name"] = name
    return result


def _parse_ingredient_core(line: str) -> Dict[str, Any]:
    """
    Parses a single ingredient line without fabricating numeric quantities or
    destroying qualitative measurements ("a pinch", "to taste", "a little", etc.).
    """
    original = clean_markdown_line(line)
    result: Dict[str, Any] = {
        "original_text": original,
        "quantity": None,
        "unit": None,
        "qualitative_amount": None,
        "ingredient_name": original.strip(" ,;:-") or original,
        "preparation_note": None,
        "quantity_note": None,
        "quantity_pattern": "unquantified",
        "parsing_confidence": "low",
        "review_status": "needs_review",
    }

    if not original:
        result["quantity_pattern"] = "empty"
        return result

    # 1. Qualitative leading forms ("a pinch of salt", "a little butter", "for frying oil")
    q_lead = QUALITATIVE_PREFIX_RE.match(original)
    if q_lead:
        phrase = re.sub(r"\s+", " ", q_lead.group("phrase").strip().casefold())
        # Normalize "a pinch of" / "a pinch" -> unit="pinch", qualitative_amount="a pinch"
        canonical_qual = re.sub(r"^a\s+", "", phrase)
        canonical_qual = re.sub(r"\s+of$", "", canonical_qual).strip()
        rest = q_lead.group("rest").strip(" ,;:-")
        core_name, prep = _split_prep_note(rest if rest else original)
        result.update({
            "quantity": None,
            "unit": canonical_qual,
            "qualitative_amount": phrase,
            "ingredient_name": core_name or original,
            "preparation_note": prep,
            "quantity_pattern": "qualitative_leading",
            "parsing_confidence": "high",
            "review_status": "parsed_qualitative",
        })
        return result

    # 2. Qualitative trailing forms ("salt to taste", "salt, to taste")
    q_trail = QUALITATIVE_SUFFIX_RE.match(original)
    if q_trail and q_trail.group("item").strip():
        phrase = re.sub(r"\s+", " ", q_trail.group("phrase").strip().casefold())
        item = q_trail.group("item").strip(" ,;:-")
        if parse_number_prefix(item)[0] is not None:
            numeric = parse_ingredient(item)
            numeric.update({"original_text": original, "qualitative_amount": phrase})
            return numeric
        core_name, prep = _split_prep_note(item)
        result.update({
            "quantity": None,
            "unit": phrase,
            "qualitative_amount": phrase,
            "ingredient_name": core_name,
            "preparation_note": prep,
            "quantity_pattern": "qualitative_trailing",
            "parsing_confidence": "high",
            "review_status": "parsed_qualitative",
        })
        return result

    # 3. Embedded-count forms ("juice of 2 lemons", "zest of 1 lemon")
    embedded = re.match(
        r"^(juice|zest|rind|peel)\s+of\s+(\d+(?:\.\d+)?)\s+(.+)$",
        original,
        re.IGNORECASE,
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
            "parsing_confidence": "high",
            "review_status": "parsed_numeric",
        })
        return result

    # Historical forms such as "two pounds and a half of flour". The ordinary
    # quantity parser recognizes "two pounds" and otherwise leaves "and a half
    # of flour" in the ingredient name. Capture the complete amount before the
    # generic quantity branch so the fractional amount is not lost.
    half_amount = re.match(
        rf"^(?P<amount>a|an|{_COUNT})\s+(?P<unit>{UNIT_PATTERN})\s+and\s+(?:a\s+)?half\s+of\s+(?P<name>.+)$",
        original,
        re.IGNORECASE,
    )
    if half_amount:
        amount_word = half_amount.group("amount").casefold()
        quantity = 1.0 if amount_word in {"a", "an"} else parse_number_prefix(amount_word)[0]
        name_raw, prep = _split_prep_note(half_amount.group("name").strip(" ,;:-"))
        result.update({
            "quantity": (quantity or 0.0) + 0.5,
            "unit": UNIT_ALIASES.get(half_amount.group("unit").casefold(), half_amount.group("unit").casefold()),
            "ingredient_name": name_raw,
            "preparation_note": prep,
            "quantity_pattern": "leading_quantity",
            "parsing_confidence": "high",
            "review_status": "parsed_numeric",
        })
        return result

    # 4. Leading numeric quantity + optional unit & parenthetical measure ("6 decagrams (4 lots) butter")
    notes: List[str] = []
    numeric_text = original
    spread = RANGE_RE.match(original)
    if spread:
        # Keep the lower bound as the quantity and record the full range
        low, high = (
            f"{NUMBER_WORDS[v.casefold()]:g}" if v.casefold() in NUMBER_WORDS else v
            for v in spread.group("low", "high")
        )
        notes.append(f"range {low}-{high}")
        numeric_text = f"{spread.group('low')} {spread.group('rest')}"
    quantity, remainder = parse_number_prefix(numeric_text)
    if quantity is not None:
        result["quantity"] = quantity
        result["quantity_pattern"] = "leading_quantity"

        size = SIZE_WORDS_RE.match(remainder)
        if size:
            notes.append(size.group("size").strip())
            remainder = remainder[size.end():]
        measure = TRAILING_MEASURE_RE.search(remainder)
        if measure and measure.start() > 0 and not re.match(
            rf"^(?:{UNIT_PATTERN})\b\.?\s*$", remainder[: measure.start()], re.IGNORECASE
        ):
            notes.append(measure.group(1))
            remainder = remainder[: measure.start()] + remainder[measure.end():]

        unit_match = re.match(
            rf"^\s*({UNIT_PATTERN})\b\.?\s*(\([^)]*\))?\s*(.*)$",
            remainder,
            re.IGNORECASE,
        )
        name_raw = ""
        if unit_match:
            unit_token, qualifier, rest = unit_match.groups()
            name_raw = re.sub(r"^of\s+", "", rest.strip(), flags=re.IGNORECASE).strip(" ,;:-")
        if unit_match and name_raw:
            result["unit"] = UNIT_ALIASES.get(unit_token.casefold(), unit_token.casefold())
            if qualifier:
                notes.append(qualifier.strip())
            result["parsing_confidence"] = "high"
            result["review_status"] = "parsed_numeric"
        else:
            # No unit, or the "unit" is the ingredient itself ("2 cloves")
            name_raw = remainder.strip(" ,;:-") or original
            result["parsing_confidence"] = "medium"
            result["review_status"] = "parsed_count_without_unit"
        result["ingredient_name"], result["preparation_note"] = _split_prep_note(name_raw)
        result["quantity_note"] = "; ".join(notes) or None
        return result

    # 5. Unquantified ingredient (including compounds like "water or milk")
    core_name, prep = _split_prep_note(original.strip(" ,;:-") or original)
    result.update({
        "ingredient_name": core_name,
        "preparation_note": prep,
        "parsing_confidence": "medium" if core_name else "low",
        "review_status": "parsed_unquantified",
    })
    return result


# ---------------------------------------------------------------------------
# Safety Screening & Completeness Validation
# ---------------------------------------------------------------------------

def evaluate_safety_flags(
    title: str,
    ingredients: Sequence[str],
    instructions: Sequence[str],
    existing_flags: Optional[Sequence[str]] = None,
) -> Tuple[List[str], Dict[str, List[str]]]:
    """
    Screens recipe text for alcohol, preservation/curing, special food handling,
    toxic/hazardous ingredients, and historical terms.
    - Recognizes and normalizes existing flags so they are not reported as missed.
    - Returns (sorted_normalized_flags, matched_terms_by_flag).
    """
    normalized_existing = {
        normalize_flag_name(f) for f in (existing_flags or []) if str(f).strip()
    }
    combined = " ".join([title, *ingredients, *instructions])
    active_flags: Set[str] = set(normalized_existing)
    evidence: Dict[str, List[str]] = {}

    for flag_name, pattern in SAFETY_RULES.items():
        matches = sorted({m.group(0).casefold() for m in pattern.finditer(combined)})
        if matches:
            active_flags.add(flag_name)
            evidence[flag_name] = matches
        elif flag_name in normalized_existing:
            evidence[flag_name] = ["(pre-existing_flag)"]

    return sorted(active_flags), evidence


def check_recipe_completeness(
    recipe_id: str,
    title: str,
    collection: Optional[str],
    source_path: str,
    raw_ingredients: Sequence[str],
    parsed_ingredients: Sequence[Dict[str, Any]],
    instructions: Sequence[str],
    prep_minutes: Optional[float],
    cook_minutes: Optional[float],
    time_errors: Sequence[str],
    extraction_method: str,
) -> List[str]:
    quality: List[str] = []
    if not recipe_id or not recipe_id.startswith("rec_openarchive_"):
        quality.append("malformed_recipe_id")
    if not title or not title.strip():
        quality.append("missing_title")
    if not collection:
        quality.append("missing_collection")
    if not source_path:
        quality.append("missing_source_attribution")

    if not raw_ingredients or not parsed_ingredients:
        quality.append("missing_ingredients")
    else:
        if any(not str(x).strip() for x in raw_ingredients):
            quality.append("empty_ingredient_row")
        if any(
            ing.get("quantity") is not None and float(ing["quantity"]) <= 0
            for ing in parsed_ingredients
        ):
            quality.append("invalid_ingredient_quantity")

    if not instructions:
        quality.append("missing_instructions")
    else:
        if any(not str(step).strip() for step in instructions):
            quality.append("empty_instruction_step")
        if any(PLACEHOLDER_INSTRUCTION_RE.match(str(step).strip()) for step in instructions):
            quality.append("placeholder_instructions")
        if len(instructions) == 1 and len(instructions[0].strip()) < 35:
            quality.append("very_short_instruction")
        if len(instructions) < 2:
            quality.append("few_or_no_instructions")

    if time_errors:
        quality.extend(time_errors)
    if extraction_method != "markdown_headings":
        quality.append("fallback_section_extraction_used")

    return list(dict.fromkeys(quality))


# ---------------------------------------------------------------------------
# Parse Single Recipe
# ---------------------------------------------------------------------------

def parse_recipe(
    member_path: str,
    raw: bytes,
    existing_safety_flags: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    text = raw.decode("utf-8-sig", errors="replace")
    metadata, body = extract_frontmatter(text)
    title = extract_title(metadata, body, member_path)
    sections = split_sections(body)
    raw_ingredients, raw_instructions, extraction_method = extract_recipe_sections(body, sections)
    description = extract_lists(sections.get("description", []))
    notes = extract_lists(sections.get("notes", []))

    parsed_ingredients = [parse_ingredient(x) for x in raw_ingredients]
    cleaned_instructions: List[str] = []
    for step in raw_instructions:
        stripped = re.sub(r"^\s*(?:step\s*)?\d+[.)]\s*", "", step, flags=re.I).strip()
        if stripped:
            cleaned_instructions.append(stripped)

    collection = extract_collection_from_path(member_path)
    digest = hashlib.sha256(member_path.encode("utf-8")).hexdigest()[:16]
    recipe_id = f"rec_openarchive_{digest}"

    time_errors: List[str] = []
    prep_minutes, prep_err = parse_time_minutes(metadata.get("prep_time") or metadata.get("prep_minutes"))
    if prep_err:
        time_errors.append(f"prep_{prep_err}")
    cook_minutes, cook_err = parse_time_minutes(metadata.get("cook_time") or metadata.get("cook_minutes"))
    if cook_err:
        time_errors.append(f"cook_{cook_err}")

    safety_flags, safety_evidence = evaluate_safety_flags(
        title=title,
        ingredients=raw_ingredients,
        instructions=cleaned_instructions,
        existing_flags=existing_safety_flags,
    )

    quality_flags = check_recipe_completeness(
        recipe_id=recipe_id,
        title=title,
        collection=collection,
        source_path=member_path,
        raw_ingredients=raw_ingredients,
        parsed_ingredients=parsed_ingredients,
        instructions=cleaned_instructions,
        prep_minutes=prep_minutes,
        cook_minutes=cook_minutes,
        time_errors=time_errors,
        extraction_method=extraction_method,
    )

    return {
        "id": recipe_id,
        "slug": re.sub(r"[^a-z0-9]+", "-", normalize_text(title)).strip("-"),
        "title_original": title,
        "title_normalized": normalize_text(title),
        "description_original": " ".join(description) if description else None,
        "prep_minutes": prep_minutes,
        "cook_minutes": cook_minutes,
        "default_servings": None,
        "ingredients": parsed_ingredients,
        "steps": [
            {"step_number": i + 1, "instruction_original": step, "duration_minutes": None}
            for i, step in enumerate(cleaned_instructions)
        ],
        "notes_original": notes,
        "source_name": "Open Recipe Archive",
        "source_collection": collection,
        "source_path": member_path,
        "source_url": "https://github.com/AdamBouhmad/open-recipe-archive",
        "review_status": "pending_review",
        "import_status": "staging_only",
        "quality_flags": quality_flags,
        "safety_review_flags": safety_flags,
        "safety_evidence": safety_evidence,
        "raw_metadata": metadata,
        "extraction_method": extraction_method,
    }


# ---------------------------------------------------------------------------
# Multi-Signal Duplicate Candidate Detection (Never Auto-Merges)
# ---------------------------------------------------------------------------

def _jaccard_similarity(set_a: Set[str], set_b: Set[str]) -> float:
    if not set_a or not set_b:
        return 0.0
    union = len(set_a | set_b)
    return (len(set_a & set_b) / union) if union else 0.0


def _token_shingles(text: str, k: int = 3) -> Set[str]:
    tokens = normalize_text(text).split()
    if not tokens:
        return set()
    if len(tokens) < k:
        return {" ".join(tokens)}
    return {" ".join(tokens[i : i + k]) for i in range(len(tokens) - k + 1)}


def _capped_neighbors(
    rank_a: int,
    order: Sequence[int],
    signatures: Sequence[Dict[str, Any]],
    token_buckets: Dict[str, List[int]],
    ing_inverted: Dict[str, List[int]],
    max_neighbors: int,
) -> Tuple[List[int], bool]:
    """
    Picks at most `max_neighbors` partners that sort after `rank_a` in title order, so
    each pair can only be produced once. Priority: exact title, adjacent titles
    (shared prefix), then recipes sharing the most title tokens / ingredients.
    Posting lists hold ranks in ascending order. Returns (ranks, was_truncated).
    """
    sig = signatures[order[rank_a]]
    tnorm = sig["tnorm"]
    total = len(order)
    chosen: Dict[int, None] = {}
    truncated = False

    # 1. Exact title: identical titles are contiguous in title order
    if tnorm:
        rank_b = rank_a + 1
        while rank_b < total and signatures[order[rank_b]]["tnorm"] == tnorm:
            if len(chosen) >= max_neighbors:
                return list(chosen), True
            chosen[rank_b] = None
            rank_b += 1

    # 2. Prefix: the next few titles alphabetically
    if tnorm:
        for rank_b in range(rank_a + 1, min(total, rank_a + 1 + SORTED_TITLE_WINDOW)):
            if len(chosen) >= max_neighbors:
                return list(chosen), True
            chosen[rank_b] = None

    # 3. Shared title tokens and ingredients, bounded per posting list
    shared: Dict[int, int] = {}
    postings = [
        (token_buckets[tok], TOKEN_WINDOW)
        for tok in sorted(set(tnorm.split())) if len(tok) >= 4
    ]
    postings += [
        (ing_inverted[ing], MAX_INGREDIENT_BUCKET)
        for ing in sorted(sig["ing_set"])
        if len(ing_inverted[ing]) <= MAX_INGREDIENT_BUCKET
    ]
    for bucket, window in postings:
        start = bisect.bisect_right(bucket, rank_a)
        if len(bucket) - start > window:
            truncated = True
        for rank_b in bucket[start : start + window]:
            if rank_b not in chosen:
                shared[rank_b] = shared.get(rank_b, 0) + 1

    room = max_neighbors - len(chosen)
    if len(shared) > room:
        truncated = True
    for rank_b, _ in sorted(shared.items(), key=lambda kv: (-kv[1], kv[0]))[:room]:
        chosen[rank_b] = None
    return list(chosen), truncated


def detect_duplicate_candidates(
    staged_recipes: List[Dict[str, Any]],
    existing_recipes_db: Sequence[dict],
    max_neighbors: int = 0,
    show_progress: bool = False,
    stats: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """
    Classifies duplicate candidates across five dimensions without ever merging or deleting:
      1. exact_normalized_title_match
      2. similar_title_match
      3. ingredient_similarity
      4. instruction_similarity
      5. high_confidence_content_duplicate_candidate

    max_neighbors=0 compares every blocked pair (exhaustive). A positive value
    uses the capped index (see _capped_neighbors), which is much faster on large
    sets but can miss pairs. `stats`, if given, receives mode and comparison counts.
    """
    candidates: List[Dict[str, Any]] = []

    # Index existing DB recipes by normalized title
    db_by_title: Dict[str, List[dict]] = defaultdict(list)
    for rec in existing_recipes_db:
        t = (
            rec.get("title_en")
            or rec.get("title_fr")
            or rec.get("title_ar")
            or rec.get("title")
            or ""
        )
        key = normalize_text(t)
        if key:
            db_by_title[key].append(rec)

    # Precompute normalized signatures for staged recipes
    signatures: List[Dict[str, Any]] = []
    title_buckets: Dict[str, List[int]] = defaultdict(list)
    token_buckets: Dict[str, List[int]] = defaultdict(list)

    total = len(staged_recipes)
    if show_progress:
        print(f"      Indexing {total:,} recipes for duplicate detection...")
    index_bar = StageProgress("Indexing", total if show_progress else 0)

    for idx, rec in enumerate(staged_recipes):
        tnorm = rec["title_normalized"]
        ing_set = {
            name
            for name in (normalize_text(i["ingredient_name"]) for i in rec["ingredients"])
            if name
        }
        instr_text = " ".join(s["instruction_original"] for s in rec["steps"])
        signatures.append({
            "tnorm": tnorm,
            "ing_set": ing_set,
            "shingles": _token_shingles(instr_text, k=3),
        })
        index_bar.update(idx + 1)

    # Postings hold "ranks": title order when capped, source order when exhaustive
    capped = max_neighbors > 0
    order: List[int] = list(range(total))
    if capped:
        order.sort(key=lambda i: (signatures[i]["tnorm"], i))
    for rank, idx in enumerate(order):
        tnorm = signatures[idx]["tnorm"]
        if tnorm:
            title_buckets[tnorm].append(rank)
            for tok in set(tnorm.split()):
                if len(tok) >= 4:
                    token_buckets[tok].append(rank)

    # 1. Compare staged recipes against existing Ntaybo DB
    for idx, rec in enumerate(staged_recipes):
        tnorm = signatures[idx]["tnorm"]
        if tnorm and tnorm in db_by_title:
            for db_rec in db_by_title[tnorm]:
                db_title = (
                    db_rec.get("title_en")
                    or db_rec.get("title_fr")
                    or db_rec.get("title_ar")
                    or db_rec.get("title")
                    or ""
                )
                candidates.append({
                    "recipe_a_id": rec["id"],
                    "recipe_a_title": rec["title_original"],
                    "collection_a": rec["source_collection"],
                    "source_path_a": rec["source_path"],
                    "recipe_b_id": str(db_rec.get("id", "existing_db")),
                    "recipe_b_title": db_title,
                    "collection_b": "ntaybo_existing_database",
                    "source_path_b": "database",
                    "classification": "exact_normalized_title_match",
                    "title_similarity": 1.0,
                    "ingredient_similarity": None,
                    "instruction_similarity": None,
                    "reason": "Exact normalized title match against existing Ntaybo recipe catalogue.",
                    "review_recommendation": "manual_side_by_side_review_do_not_auto_merge",
                })

    # 2. Pairwise archive comparison using candidate blocking (shared title token or shared ingredients)
    ing_inverted: Dict[str, List[int]] = defaultdict(list)
    for rank, idx in enumerate(order):
        for ing in signatures[idx]["ing_set"]:
            ing_inverted[ing].append(rank)

    if show_progress:
        label = f"capped at {max_neighbors} neighbors per recipe" if capped else "exhaustive"
        print(f"      Comparing duplicate candidates ({label})...")
    compare_bar = StageProgress("Duplicates", total if show_progress else 0)

    pairs_compared = 0
    recipes_capped = 0
    pair_rows: List[Tuple[int, int, Dict[str, Any]]] = []
    for rank_a in range(total):
        first = order[rank_a]
        sig_first = signatures[first]
        if capped:
            neighbors, truncated = _capped_neighbors(
                rank_a, order, signatures, token_buckets, ing_inverted, max_neighbors
            )
            recipes_capped += truncated
        else:
            found: Set[int] = set()
            if sig_first["tnorm"]:
                found.update(title_buckets.get(sig_first["tnorm"], []))
                for tok in set(sig_first["tnorm"].split()):
                    if len(tok) >= 4:
                        found.update(token_buckets.get(tok, []))
            for ing in sig_first["ing_set"]:
                if len(ing_inverted[ing]) <= MAX_INGREDIENT_BUCKET:
                    found.update(ing_inverted[ing])
            neighbors = [r for r in found if r > rank_a]

        for rank_b in neighbors:
            # "a" is always the recipe that appears first in the source order
            idx_a, idx_b = sorted((first, order[rank_b]))
            pairs_compared += 1
            rec_a = staged_recipes[idx_a]
            sig_a = signatures[idx_a]

            rec_b = staged_recipes[idx_b]
            sig_b = signatures[idx_b]

            exact_title = bool(sig_a["tnorm"] and sig_a["tnorm"] == sig_b["tnorm"])
            ing_sim = _jaccard_similarity(sig_a["ing_set"], sig_b["ing_set"])
            instr_sim = _jaccard_similarity(sig_a["shingles"], sig_b["shingles"])

            title_sim = 1.0 if exact_title else 0.0
            if not exact_title and sig_a["tnorm"] and sig_b["tnorm"]:
                matcher = difflib.SequenceMatcher(None, sig_a["tnorm"], sig_b["tnorm"])
                # quick ratios are upper bounds: below 0.84 the title cannot qualify,
                # so the full ratio is only computed if the pair is reported anyway.
                if (
                    ing_sim >= 0.70
                    or instr_sim >= 0.65
                    or (matcher.real_quick_ratio() >= 0.84 and matcher.quick_ratio() >= 0.84)
                ):
                    title_sim = matcher.ratio()

            reasons: List[str] = []
            if exact_title:
                reasons.append("exact_normalized_title")
            elif title_sim >= 0.84:
                reasons.append(f"similar_title({title_sim:.2f})")
            if ing_sim >= 0.70:
                reasons.append(f"ingredient_similarity({ing_sim:.2f})")
            if instr_sim >= 0.65:
                reasons.append(f"instruction_similarity({instr_sim:.2f})")

            if not reasons:
                continue

            if (exact_title or title_sim >= 0.84) and ing_sim >= 0.75 and instr_sim >= 0.65:
                classification = "high_confidence_content_duplicate_candidate"
            elif exact_title:
                classification = "exact_normalized_title_match"
            elif title_sim >= 0.84:
                classification = "similar_title_match"
            elif ing_sim >= 0.70 and instr_sim >= 0.65:
                classification = "high_confidence_content_duplicate_candidate"
            elif ing_sim >= 0.70:
                classification = "ingredient_similarity"
            else:
                classification = "instruction_similarity"

            pair_rows.append((idx_a, idx_b, {
                "recipe_a_id": rec_a["id"],
                "recipe_a_title": rec_a["title_original"],
                "collection_a": rec_a["source_collection"],
                "source_path_a": rec_a["source_path"],
                "recipe_b_id": rec_b["id"],
                "recipe_b_title": rec_b["title_original"],
                "collection_b": rec_b["source_collection"],
                "source_path_b": rec_b["source_path"],
                "classification": classification,
                "title_similarity": round(title_sim, 4),
                "ingredient_similarity": round(ing_sim, 4),
                "instruction_similarity": round(instr_sim, 4),
                "reason": "; ".join(reasons),
                "review_recommendation": "manual_side_by_side_review_do_not_auto_merge",
            }))
        compare_bar.update(rank_a + 1)

    pair_rows.sort(key=lambda item: (item[0], item[1]))
    candidates.extend(row for _, _, row in pair_rows)
    if stats is not None:
        stats.update({
            "mode": "capped" if capped else "exhaustive",
            "max_neighbors": max_neighbors if capped else None,
            "pairs_compared": pairs_compared,
            "recipes_capped": recipes_capped,
        })
    return candidates


# ---------------------------------------------------------------------------
# Mutually Exclusive Review Buckets
# ---------------------------------------------------------------------------

def assign_review_bucket(
    safety_flags: Sequence[str],
    quality_flags: Sequence[str],
    has_duplicate_candidate: bool,
) -> str:
    """
    Mutually exclusive primary review bucket priority:
      1. special_review   (any safety review flag present)
      2. quality_review   (completeness/quality issue present)
      3. duplicate_review (duplicate candidate match present)
      4. standard_review  (clean recipe ready for standard editorial review)
    """
    if safety_flags:
        return "special_review"
    if quality_flags:
        return "quality_review"
    if has_duplicate_candidate:
        return "duplicate_review"
    return "standard_review"


# ---------------------------------------------------------------------------
# CSV / Report Writers
# ---------------------------------------------------------------------------

def write_csv(
    path: Path,
    rows: List[Dict[str, Any]],
    fieldnames: List[str],
    progress: Optional[StageProgress] = None,
) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for count, row in enumerate(rows, 1):
            writer.writerow(row)
            if progress:
                progress.update(count)


def write_json_list(path: Path, items: Sequence[Any], progress: Optional[StageProgress] = None) -> None:
    """Streams a list item by item; same text as json.dumps(items, ensure_ascii=False, indent=2)."""
    with path.open("w", encoding="utf-8") as fh:
        if not items:
            fh.write("[]")
            return
        fh.write("[\n")
        for count, item in enumerate(items, 1):
            if count > 1:
                fh.write(",\n")
            block = json.dumps(item, ensure_ascii=False, indent=2)
            fh.write("  " + block.replace("\n", "\n  "))
            if progress:
                progress.update(count)
        fh.write("\n]")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class ReportProgress:
    """Numbered per-file progress for the report-writing stage."""

    def __init__(self, total_files: int):
        self.total_files = total_files
        self.done = 0
        self.started = time.monotonic()

    def write(self, path: Path, rows: int, writer) -> None:
        """Runs writer(row_progress_bar), printing a header, row bar and result line."""
        self.done += 1
        tag = f"[{self.done:>2}/{self.total_files}]"
        print(f"  {tag} {path.name}", flush=True)
        file_started = time.monotonic()
        writer(StageProgress(path.name, rows))
        now = time.monotonic()
        print(
            f"          done: {path.stat().st_size:,} bytes in {now - file_started:.1f}s | "
            f"{self.done / self.total_files * 100:5.1f}% of files | stage elapsed {StageProgress._fmt_duration(now - self.started)}",
            flush=True,
        )


def build_diagnostic_text_report(summary: Dict[str, Any], unmatched_rows: List[Dict[str, Any]], duplicate_rows: List[Dict[str, Any]]) -> str:
    lines: List[str] = []
    add = lines.append
    add("=" * 72)
    add("NTAYBO OPEN RECIPE ARCHIVE V4 - DIAGNOSTIC AUDIT REPORT")
    add("=" * 72)
    add(f"Generated (UTC):        {summary['run_timestamp_utc']}")
    add(f"Importer Version:       {summary['importer_version']}")
    add(f"Archive File:           {summary['archive_filename']} ({summary['archive_size_bytes']:,} bytes)")
    add(f"Live Database Modified: {summary['live_database_modified']}")
    add("")
    add("1. ARCHIVE & COLLECTION COVERAGE")
    add(f"  Total ZIP entries:         {summary['total_zip_entries']:,}")
    add(f"  Total Markdown files:      {summary['total_markdown_files']:,}")
    add(f"  Eligible recipe files:     {summary['total_eligible_recipe_files']:,}")
    add(f"  Collections discovered:    {summary['total_collections']:,}")
    add(f"  Collections represented:   {summary['collection_coverage']['collections_represented']:,}")
    add(f"  Collection coverage:       {summary['collection_coverage']['coverage_percentage']:.2f}%")
    add(f"  Sampling strategy:         {summary['sampling_strategy']} (seed={summary['seed']})")
    add(f"  Selected sample size:      {summary['selected_sample_size']:,}")
    add("")
    add("2. PARSING & INGREDIENT MAPPING")
    add(f"  Recipes parsed:            {summary['recipes_parsed']:,}")
    add(f"  Parse errors:              {summary['parse_errors']:,}")
    add(f"  Total ingredient rows:     {summary['ingredient_rows']:,}")
    add(f"  Mapped ingredients:        {summary['mapped_ingredients']:,}")
    add(f"  Unmatched ingredients:     {summary['unmatched_ingredients']:,}")
    add(f"  Mapping rate:              {summary['mapping_percentage']:.2f}%")
    add(f"  Qualitative rows kept:     {summary['qualitative_ingredient_rows']:,}")
    add("")
    add("3. REVIEW BUCKETS (MUTUALLY EXCLUSIVE)")
    for bucket, count in summary["review_bucket_counts"].items():
        add(f"  {bucket:<24} {count:,}")
    add("")
    add("4. SAFETY SCREENING FLAGS (REVIEW TRIGGERS ONLY)")
    for flag, count in summary["safety_review_counts"].items():
        add(f"  {flag:<48} {count:,}")
    add("")
    add("5. DUPLICATE CANDIDATE CLASSIFICATIONS (NO AUTO-MERGE)")
    for cls, count in summary["duplicate_classification_counts"].items():
        add(f"  {cls:<48} {count:,}")
    scan = summary["duplicate_scan"]
    add(f"  Scan mode: {scan['mode']} | pairs compared: {scan['pairs_compared']:,}")
    if scan["mode"] == "capped":
        add(
            f"  Cap {scan['max_neighbors']} per recipe; {scan['recipes_capped']:,} recipes had "
            "more possible neighbors than were compared, so some pairs may be missing."
        )
    add("")
    add("6. SAMPLE UNMATCHED INGREDIENTS (TOP 15)")
    if not unmatched_rows:
        add("  (none)")
    else:
        for idx, row in enumerate(unmatched_rows[:15], 1):
            add(
                f"  {idx:2d}. [{row['collection']}] {row['recipe_title']} -> "
                f"name='{row['ingredient_name']}' | raw='{row['ingredient_original']}' | status={row['mapping_status']}"
            )
    add("")
    add("7. SAMPLE DUPLICATE CANDIDATES (TOP 15)")
    if not duplicate_rows:
        add("  (none)")
    else:
        for idx, row in enumerate(duplicate_rows[:15], 1):
            add(
                f"  {idx:2d}. [{row['classification']}] '{row['recipe_a_title']}' ({row['collection_a']}) "
                f"<-> '{row['recipe_b_title']}' ({row['collection_b']}) | {row['reason']}"
            )
    add("")
    add("8. DATA INTEGRITY & READINESS NOTE")
    add("  - All outputs remain strictly in staging (v1 and v2 outputs untouched).")
    add("  - Live Ntaybo database was NOT modified.")
    add("  - Safety and duplicate flags are review triggers requiring human triage before live import.")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Main Execution Pipeline
# ---------------------------------------------------------------------------

def run_v4_pipeline(
    zip_path: Path,
    output_dir: Path,
    sample_limit: int = 620,
    seed: int = 42,
    full: bool = False,
    max_member_mb: float = 2.0,
    max_neighbors: int = DEFAULT_MAX_NEIGHBORS,
    ingredients_path: Path = INGREDIENTS_PATH,
) -> Tuple[int, Dict[str, Any]]:
    started = time.monotonic()

    print("=" * 72)
    print("NTAYBO OPEN RECIPE ARCHIVE IMPORTER V4")
    print("=" * 72)
    print(f"Archive:    {zip_path}")
    print(f"Output Dir: {output_dir}")
    if "onedrive" in str(output_dir).casefold():
        print("Note:       Output is inside OneDrive; sync can slow or lock large files "
              "(use --local-output).")
    print("Safety:     Staging-only mode (Live database writes strictly disabled)")
    print()

    # Load existing project JSONs read-only for duplicate/ingredient checks
    recipes_db = load_json_list(RECIPES_PATH, "Existing recipe database")
    ingredients_db = load_json_list(ingredients_path, "Ingredient catalogue")
    lookup = build_ingredient_lookup(ingredients_db)
    print(f"Catalogue:  {ingredients_path} ({len(ingredients_db):,} entries)")

    staged_recipes: List[Dict[str, Any]] = []
    ingredient_rows: List[Dict[str, Any]] = []
    unmatched_rows: List[Dict[str, Any]] = []
    safety_rows: List[Dict[str, Any]] = []
    quality_rows: List[Dict[str, Any]] = []
    error_rows: List[Dict[str, Any]] = []
    total_bytes_read = 0
    max_member_bytes = int(max_member_mb * 1024 * 1024)

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            print("[1/5] Inspecting archive & discovering collections...")
            p1 = StageProgress("Inspecting", 1)
            by_collection, inventory = discover_eligible_members(zf)
            p1.update(1, force=True)

            print("[2/5] Building deterministic stratified sample...")
            p2 = StageProgress("Sampling", 1)
            selected_members, coverage_info = stratified_sample_members(
                by_collection=by_collection,
                sample_limit=sample_limit,
                seed=seed,
                full=full,
            )
            p2.update(1, force=True)

            total_selected = len(selected_members)
            print(f"[3/5] Parsing {total_selected:,} recipe files across {coverage_info['collections_represented']} collections...")
            p3 = StageProgress("Parsing", total_selected)

            for idx, info in enumerate(selected_members, 1):
                member_path = info.filename
                if info.file_size > max_member_bytes:
                    error_rows.append({
                        "source_path": member_path,
                        "error_type": "member_exceeds_size_limit",
                        "error_detail": f"{info.file_size} > {max_member_bytes}",
                        "size_bytes": info.file_size,
                    })
                    p3.update(idx)
                    continue
                if total_bytes_read + info.file_size > MAX_TOTAL_READ_BYTES:
                    error_rows.append({
                        "source_path": member_path,
                        "error_type": "total_uncompressed_read_limit_reached",
                        "error_detail": str(total_bytes_read),
                        "size_bytes": info.file_size,
                    })
                    p3.update(total_selected, force=True)
                    break

                try:
                    raw = zf.read(info)
                    total_bytes_read += len(raw)
                    recipe = parse_recipe(member_path, raw)
                    staged_recipes.append(recipe)
                except Exception as exc:
                    error_rows.append({
                        "source_path": member_path,
                        "error_type": type(exc).__name__,
                        "error_detail": str(exc),
                        "size_bytes": info.file_size,
                    })
                p3.update(idx)

    except zipfile.BadZipFile:
        print(f"ERROR: Invalid or corrupted ZIP file: {zip_path}")
        return 3, {}
    except Exception as exc:
        print(f"ERROR: Failed reading archive {zip_path}: {type(exc).__name__}: {exc}")
        return 4, {}

    print("[4/5] Mapping ingredients, detecting duplicate candidates & classifying review buckets...")
    p4 = StageProgress("Analyzing", max(1, len(staged_recipes)))

    # Map ingredients
    mapped_count = 0
    qualitative_count = 0
    status_counts: Counter = Counter()
    phrase_cache: Dict[str, List[Component]] = {}
    for idx, recipe in enumerate(staged_recipes, 1):
        rec_mapped = 0
        expanded_ingredients: List[Dict[str, Any]] = []
        for ing in recipe["ingredients"]:
            if ing["qualitative_amount"] is not None:
                qualitative_count += 1
            components = resolve_ingredient_phrase(ing["ingredient_name"], lookup, phrase_cache)
            ing["mapping_note"] = ""
            if components:
                lines = [ing]
                if len(components) > 1:
                    # Compound line ("salt and pepper"): one row per component. The line's numeric
                    # quantity cannot be split honestly, so it is cleared and the source text is kept.
                    lines = [dict(ing) for _ in components]
                for line, comp in zip(lines, components):
                    line["ingredient_id"] = comp.item.get("id")
                    line["catalogue_match"] = (
                        comp.item.get("canonical_name") or comp.item.get("name_en") or comp.part
                    )
                    line["mapping_status"] = comp.status
                    line["mapping_note"] = comp.note or ""
                    if len(components) > 1:
                        line["ingredient_name"] = comp.part
                        line["quantity"] = None
                        line["unit"] = None
                    status_counts[comp.status] += 1
                    mapped_count += 1
                    rec_mapped += 1
                    expanded_ingredients.append(line)
            else:
                ing["ingredient_id"] = None
                ing["catalogue_match"] = None
                ing["mapping_status"] = (
                    "unmatched_parser_low_confidence"
                    if ing["parsing_confidence"] == "low"
                    else "unmatched_catalogue_gap"
                )
                expanded_ingredients.append(ing)
                unmatched_rows.append({
                    "recipe_id": recipe["id"],
                    "recipe_title": recipe["title_original"],
                    "collection": recipe["source_collection"],
                    "source_path": recipe["source_path"],
                    "ingredient_original": ing["original_text"],
                    "ingredient_name": ing["ingredient_name"],
                    "quantity": ing["quantity"],
                    "unit": ing["unit"],
                    "qualitative_amount": ing["qualitative_amount"],
                    "quantity_note": ing["quantity_note"],
                    "preparation_note": ing["preparation_note"],
                    "mapping_status": ing["mapping_status"],
                    "parsing_confidence": ing["parsing_confidence"],
                })
        recipe["ingredients"] = expanded_ingredients
        for ing_idx, ing in enumerate(expanded_ingredients, 1):
            ingredient_rows.append({
                "recipe_id": recipe["id"],
                "recipe_title": recipe["title_original"],
                "collection": recipe["source_collection"],
                "line_number": ing_idx,
                "original_text": ing["original_text"],
                "ingredient_name": ing["ingredient_name"],
                "quantity": ing["quantity"],
                "unit": ing["unit"],
                "qualitative_amount": ing["qualitative_amount"],
                "quantity_note": ing["quantity_note"],
                "preparation_note": ing["preparation_note"],
                "ingredient_id": ing["ingredient_id"],
                "catalogue_match": ing["catalogue_match"],
                "mapping_status": ing["mapping_status"],
                "mapping_note": ing["mapping_note"],
                "parsing_confidence": ing["parsing_confidence"],
                "review_status": ing["review_status"],
            })

        recipe["mapped_ingredients"] = rec_mapped
        recipe["unmatched_ingredients"] = len(recipe["ingredients"]) - rec_mapped
        p4.update(idx)
    if not staged_recipes:
        p4.update(1, force=True)

    # Duplicate candidates
    use_cap = full or len(staged_recipes) > CAPPED_MODE_THRESHOLD
    scan_stats: Dict[str, Any] = {}
    duplicate_rows = detect_duplicate_candidates(
        staged_recipes,
        recipes_db,
        max_neighbors=max_neighbors if use_cap else 0,
        show_progress=True,
        stats=scan_stats,
    )
    dup_recipe_ids: Set[str] = set()
    dup_class_counts: Counter[str] = Counter()
    for d in duplicate_rows:
        dup_recipe_ids.add(d["recipe_a_id"])
        if d["collection_b"] != "ntaybo_existing_database":
            dup_recipe_ids.add(d["recipe_b_id"])
        dup_class_counts[d["classification"]] += 1

    # Assign mutually exclusive review buckets & collect safety/quality rows
    bucket_counts: Counter[str] = Counter()
    safety_flag_counts: Counter[str] = Counter()
    quality_flag_counts: Counter[str] = Counter()

    for recipe in staged_recipes:
        is_dup = recipe["id"] in dup_recipe_ids
        recipe["duplicate_candidate"] = is_dup
        bucket = assign_review_bucket(
            safety_flags=recipe["safety_review_flags"],
            quality_flags=recipe["quality_flags"],
            has_duplicate_candidate=is_dup,
        )
        recipe["review_bucket"] = bucket
        bucket_counts[bucket] += 1

        for sf in recipe["safety_review_flags"]:
            safety_flag_counts[sf] += 1
        if recipe["safety_review_flags"]:
            safety_rows.append({
                "recipe_id": recipe["id"],
                "recipe_title": recipe["title_original"],
                "collection": recipe["source_collection"],
                "source_path": recipe["source_path"],
                "review_bucket": bucket,
                "safety_flags": "|".join(recipe["safety_review_flags"]),
                "matched_terms": json.dumps(recipe["safety_evidence"], ensure_ascii=False),
                "review_status": "requires_human_safety_review",
            })

        for qf in recipe["quality_flags"]:
            quality_flag_counts[qf] += 1
        if recipe["quality_flags"]:
            quality_rows.append({
                "recipe_id": recipe["id"],
                "recipe_title": recipe["title_original"],
                "collection": recipe["source_collection"],
                "source_path": recipe["source_path"],
                "review_bucket": bucket,
                "quality_flags": "|".join(recipe["quality_flags"]),
                "ingredient_count": len(recipe["ingredients"]),
                "instruction_count": len(recipe["steps"]),
            })

    print("[5/5] Writing isolated v4 diagnostic reports...")
    reports = ReportProgress(12)
    output_dir.mkdir(parents=True, exist_ok=True)

    staging_csv_path = output_dir / "archive_recipes_staging_v4.csv"
    staging_json_path = output_dir / "archive_recipes_staging_v4.json"
    ingredients_csv_path = output_dir / "archive_ingredients_v4.csv"
    unmatched_csv_path = output_dir / "archive_unmatched_ingredients_v4.csv"
    duplicates_csv_path = output_dir / "archive_duplicate_candidates_v4.csv"
    safety_csv_path = output_dir / "archive_safety_review_v4.csv"
    quality_csv_path = output_dir / "archive_quality_review_v4.csv"
    coverage_csv_path = output_dir / "archive_collection_coverage_v4.csv"
    errors_csv_path = output_dir / "archive_parse_errors_v4.csv"
    summary_json_path = output_dir / "archive_import_summary_v4.json"
    diagnostic_txt_path = output_dir / "archive_diagnostic_report_v4.txt"
    manifest_json_path = output_dir / "archive_manifest_v4.json"

    staging_flat = [
        {
            "id": r["id"],
            "title_original": r["title_original"],
            "collection": r["source_collection"],
            "prep_minutes": r["prep_minutes"],
            "cook_minutes": r["cook_minutes"],
            "ingredient_count": len(r["ingredients"]),
            "instruction_count": len(r["steps"]),
            "mapped_ingredients": r["mapped_ingredients"],
            "unmatched_ingredients": r["unmatched_ingredients"],
            "review_bucket": r["review_bucket"],
            "duplicate_candidate": r["duplicate_candidate"],
            "safety_review_flags": "|".join(r["safety_review_flags"]),
            "quality_flags": "|".join(r["quality_flags"]),
            "extraction_method": r["extraction_method"],
            "source_path": r["source_path"],
        }
        for r in staged_recipes
    ]

    reports.write(staging_csv_path, len(staging_flat), lambda bar: write_csv(
        staging_csv_path,
        staging_flat,
        [
            "id", "title_original", "collection", "prep_minutes", "cook_minutes",
            "ingredient_count", "instruction_count", "mapped_ingredients",
            "unmatched_ingredients", "review_bucket", "duplicate_candidate",
            "safety_review_flags", "quality_flags", "extraction_method", "source_path",
        ],
        progress=bar,
    ))
    reports.write(staging_json_path, len(staged_recipes),
                  lambda bar: write_json_list(staging_json_path, staged_recipes, bar))

    reports.write(ingredients_csv_path, len(ingredient_rows), lambda bar: write_csv(
        ingredients_csv_path,
        ingredient_rows,
        [
            "recipe_id", "recipe_title", "collection", "line_number", "original_text",
            "ingredient_name", "quantity", "unit", "qualitative_amount", "quantity_note", "preparation_note",
            "ingredient_id", "catalogue_match", "mapping_status", "mapping_note", "parsing_confidence",
            "review_status",
        ],
        progress=bar,
    ))
    reports.write(unmatched_csv_path, len(unmatched_rows), lambda bar: write_csv(
        unmatched_csv_path,
        unmatched_rows,
        [
            "recipe_id", "recipe_title", "collection", "source_path", "ingredient_original",
            "ingredient_name", "quantity", "unit", "qualitative_amount", "quantity_note", "preparation_note",
            "mapping_status", "parsing_confidence",
        ],
        progress=bar,
    ))
    reports.write(duplicates_csv_path, len(duplicate_rows), lambda bar: write_csv(
        duplicates_csv_path,
        duplicate_rows,
        [
            "recipe_a_id", "recipe_a_title", "collection_a", "source_path_a",
            "recipe_b_id", "recipe_b_title", "collection_b", "source_path_b",
            "classification", "title_similarity", "ingredient_similarity",
            "instruction_similarity", "reason", "review_recommendation",
        ],
        progress=bar,
    ))
    reports.write(safety_csv_path, len(safety_rows), lambda bar: write_csv(
        safety_csv_path,
        safety_rows,
        [
            "recipe_id", "recipe_title", "collection", "source_path",
            "review_bucket", "safety_flags", "matched_terms", "review_status",
        ],
        progress=bar,
    ))
    reports.write(quality_csv_path, len(quality_rows), lambda bar: write_csv(
        quality_csv_path,
        quality_rows,
        [
            "recipe_id", "recipe_title", "collection", "source_path",
            "review_bucket", "quality_flags", "ingredient_count", "instruction_count",
        ],
        progress=bar,
    ))

    coverage_rows = [
        {
            "collection": col,
            "recipes_available": info["available"],
            "recipes_selected": info["selected"],
            "selection_rate_pct": info["selection_rate_pct"],
            "represented_in_sample": info["selected"] > 0,
        }
        for col, info in sorted(coverage_info["per_collection"].items())
    ]
    reports.write(coverage_csv_path, len(coverage_rows), lambda bar: write_csv(
        coverage_csv_path,
        coverage_rows,
        ["collection", "recipes_available", "recipes_selected", "selection_rate_pct", "represented_in_sample"],
        progress=bar,
    ))
    reports.write(errors_csv_path, len(error_rows), lambda bar: write_csv(
        errors_csv_path,
        error_rows,
        ["source_path", "error_type", "error_detail", "size_bytes"],
        progress=bar,
    ))

    total_ing_rows = len(ingredient_rows)
    mapping_pct = round((mapped_count / total_ing_rows * 100.0) if total_ing_rows else 0.0, 2)
    elapsed = round(time.monotonic() - started, 3)

    summary: Dict[str, Any] = {
        "importer_version": "v4",
        "run_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "archive_filename": zip_path.name,
        "archive_path": str(zip_path),
        "archive_size_bytes": zip_path.stat().st_size,
        "total_zip_entries": inventory["total_zip_entries"],
        "total_markdown_files": inventory["total_markdown_files"],
        "total_eligible_recipe_files": inventory["eligible_recipe_files"],
        "excluded_markdown_files": inventory["excluded_markdown_files"],
        "total_collections": inventory["collections_discovered"],
        "selected_sample_size": len(selected_members),
        "sampling_strategy": coverage_info["strategy"],
        "seed": seed,
        "collection_coverage": {
            "collections_discovered": coverage_info["collections_discovered"],
            "collections_represented": coverage_info["collections_represented"],
            "coverage_percentage": coverage_info["coverage_percentage"],
            "per_collection": coverage_info["per_collection"],
        },
        "recipes_parsed": len(staged_recipes),
        "parse_errors": len(error_rows),
        "ingredient_rows": total_ing_rows,
        "mapped_ingredients": mapped_count,
        "unmatched_ingredients": len(unmatched_rows),
        "qualitative_ingredient_rows": qualitative_count,
        "mapping_percentage": mapping_pct,
        "mapping_by_status": dict(status_counts),
        "recipes_with_missing_ingredients": sum(
            1 for r in staged_recipes if "missing_ingredients" in r["quality_flags"]
        ),
        "recipes_with_missing_instructions": sum(
            1 for r in staged_recipes if "missing_instructions" in r["quality_flags"]
        ),
        "recipes_with_placeholder_instructions": sum(
            1 for r in staged_recipes if "placeholder_instructions" in r["quality_flags"]
        ),
        "duplicate_candidates": len(duplicate_rows),
        "duplicate_scan": scan_stats,
        "duplicate_classification_counts": {
            "exact_normalized_title_match": dup_class_counts["exact_normalized_title_match"],
            "similar_title_match": dup_class_counts["similar_title_match"],
            "ingredient_similarity": dup_class_counts["ingredient_similarity"],
            "instruction_similarity": dup_class_counts["instruction_similarity"],
            "high_confidence_content_duplicate_candidate": dup_class_counts[
                "high_confidence_content_duplicate_candidate"
            ],
        },
        "safety_review_counts": {
            "contains_or_mentions_alcohol": safety_flag_counts["contains_or_mentions_alcohol"],
            "historical_preservation_or_curing_review": safety_flag_counts[
                "historical_preservation_or_curing_review"
            ],
            "special_food_handling_review": safety_flag_counts["special_food_handling_review"],
            "potentially_toxic_or_hazardous_ingredient_review": safety_flag_counts[
                "potentially_toxic_or_hazardous_ingredient_review"
            ],
            "historical_recipe_review": safety_flag_counts["historical_recipe_review"],
        },
        "quality_flag_counts": dict(quality_flag_counts),
        "review_bucket_counts": {
            "standard_review": bucket_counts["standard_review"],
            "quality_review": bucket_counts["quality_review"],
            "special_review": bucket_counts["special_review"],
            "duplicate_review": bucket_counts["duplicate_review"],
        },
        "processing_duration_seconds": elapsed,
        "live_database_modified": False,
        "v1_and_v2_preserved": True,
    }

    reports.write(summary_json_path, 0, lambda _: summary_json_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"))
    reports.write(diagnostic_txt_path, 0, lambda _: diagnostic_txt_path.write_text(
        build_diagnostic_text_report(summary, unmatched_rows, duplicate_rows), encoding="utf-8"))

    generated_files = [
        summary_json_path,
        staging_csv_path,
        staging_json_path,
        ingredients_csv_path,
        unmatched_csv_path,
        duplicates_csv_path,
        safety_csv_path,
        quality_csv_path,
        coverage_csv_path,
        errors_csv_path,
        diagnostic_txt_path,
    ]
    def write_manifest(bar: StageProgress) -> None:
        bar.total = len(generated_files)  # progress = files hashed
        artifacts = []
        for count, artifact in enumerate(generated_files, 1):
            artifacts.append({
                "filename": artifact.name,
                "size_bytes": artifact.stat().st_size,
                "sha256": sha256_file(artifact),
            })
            bar.update(count)
        manifest = {
            "importer_version": "v4",
            "generated_at_utc": summary["run_timestamp_utc"],
            "output_directory": str(output_dir),
            "live_database_modified": False,
            "artifacts": artifacts,
        }
        manifest_json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    reports.write(manifest_json_path, 0, write_manifest)

    # Compact terminal summary (Section 19 format)
    print()
    print("=" * 56)
    print("NTAYBO OPEN RECIPE ARCHIVE V4 — COMPLETE")
    print("=" * 56)
    print()
    print("ARCHIVE")
    print(f"  Eligible recipe files:       {summary['total_eligible_recipe_files']:,}")
    print(f"  Collections:                 {summary['total_collections']:,}")
    print(f"  Collections represented:     {summary['collection_coverage']['collections_represented']:,}")
    print()
    print("PROCESSING")
    print(f"  Recipes selected:            {summary['selected_sample_size']:,}")
    print(f"  Recipes parsed:              {summary['recipes_parsed']:,}")
    print(f"  Parse errors:                {summary['parse_errors']:,}")
    print()
    print("INGREDIENTS")
    print(f"  Ingredient rows:             {summary['ingredient_rows']:,}")
    print(f"  Mapped:                      {summary['mapped_ingredients']:,}")
    print(f"  Unmatched:                   {summary['unmatched_ingredients']:,}")
    print(f"  Mapping rate:                {summary['mapping_percentage']:.2f}%")
    for status_name, status_total in sorted(summary.get("mapping_by_status", {}).items()):
        print(f"    {status_name}: {status_total:,}")
    print()
    print("QUALITY")
    print(f"  Missing ingredients:         {summary['recipes_with_missing_ingredients']:,}")
    print(f"  Missing instructions:        {summary['recipes_with_missing_instructions']:,}")
    print(f"  Placeholder instructions:    {summary['recipes_with_placeholder_instructions']:,}")
    print()
    print("DUPLICATES")
    print(f"  Exact title candidates:      {summary['duplicate_classification_counts']['exact_normalized_title_match']:,}")
    print(f"  Similar title candidates:    {summary['duplicate_classification_counts']['similar_title_match']:,}")
    content_dups = (
        summary["duplicate_classification_counts"]["ingredient_similarity"]
        + summary["duplicate_classification_counts"]["instruction_similarity"]
        + summary["duplicate_classification_counts"]["high_confidence_content_duplicate_candidate"]
    )
    print(f"  Content similarity candidates: {content_dups:,}")
    print()
    print("SAFETY REVIEW")
    print(f"  Alcohol flags:               {summary['safety_review_counts']['contains_or_mentions_alcohol']:,}")
    print(f"  Preservation flags:          {summary['safety_review_counts']['historical_preservation_or_curing_review']:,}")
    print(f"  Food handling flags:         {summary['safety_review_counts']['special_food_handling_review']:,}")
    print()
    print("REVIEW BUCKETS")
    print(f"  Standard:                    {summary['review_bucket_counts']['standard_review']:,}")
    print(f"  Quality:                     {summary['review_bucket_counts']['quality_review']:,}")
    print(f"  Special:                     {summary['review_bucket_counts']['special_review']:,}")
    print(f"  Duplicate:                   {summary['review_bucket_counts']['duplicate_review']:,}")
    print()
    print("DATABASE")
    print("  Live database modified:      NO")
    print()
    print("REPORT DIRECTORY:")
    print(f"  {output_dir}")
    print()
    print("=" * 56)

    return 0, summary


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Ntaybo Open Recipe Archive Importer v4 (conservative reviewed alias expansion) (Staging & Diagnostic Edition)"
    )
    parser.add_argument(
        "--archive",
        "--zip",
        dest="archive_path",
        default=str(DEFAULT_ZIP),
        help="Path to open-recipe-archive-main.zip (default: scripts/open-recipe-archive-main.zip).",
    )
    destination = parser.add_mutually_exclusive_group()
    destination.add_argument(
        "--output",
        dest="output_dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Output report directory (default: data/imports/open_recipe_archive_v4).",
    )
    destination.add_argument(
        "--local-output",
        action="store_true",
        help="Write reports to ~/ntaybo_reports/open_recipe_archive_v4 (outside OneDrive).",
    )
    parser.add_argument(
        "--ingredients",
        dest="ingredients_path",
        help="Ingredient catalogue JSON (default: data/ingredients/tunisian_ingredients_expanded.json).",
    )
    parser.add_argument(
        "--max-neighbors",
        type=int,
        default=DEFAULT_MAX_NEIGHBORS,
        help=(
            f"Duplicate comparisons per recipe on --full or >{CAPPED_MODE_THRESHOLD:,} recipes "
            f"(default: {DEFAULT_MAX_NEIGHBORS}; 0 = exhaustive, very slow on large sets)."
        ),
    )
    parser.add_argument(
        "--sample-limit",
        type=int,
        default=620,
        help="Stratified sample target across all collections (default: 620).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducible stratified sampling (default: 42).",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Process every eligible recipe Markdown file in the archive (overrides --sample-limit).",
    )
    parser.add_argument(
        "--max-member-mb",
        type=float,
        default=2.0,
        help="Maximum uncompressed Markdown member size in MB (default: 2.0).",
    )
    return parser


def resolve_output_dir(args: argparse.Namespace) -> Path:
    if args.local_output:
        return LOCAL_OUTPUT_DIR
    output_dir = Path(args.output_dir).expanduser()
    if not output_dir.is_absolute():
        output_dir = (Path.cwd() / output_dir).resolve()
    return output_dir


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if args.sample_limit < 0:
        parser.error("--sample-limit must be >= 0.")
    if args.max_member_mb <= 0:
        parser.error("--max-member-mb must be > 0.")

    zip_path = Path(args.archive_path).expanduser()
    if not zip_path.is_absolute():
        zip_path = (Path.cwd() / zip_path).resolve()
    if not zip_path.is_file():
        print(f"ERROR: Archive ZIP file not found: {zip_path}")
        return 2

    if args.max_neighbors < 0:
        parser.error("--max-neighbors must be >= 0.")
    output_dir = resolve_output_dir(args)
    ingredients_path = INGREDIENTS_PATH
    if args.ingredients_path:
        ingredients_path = Path(args.ingredients_path).expanduser().resolve()
        if not ingredients_path.is_file():
            print(f"ERROR: Ingredient catalogue not found: {ingredients_path}")
            return 2

    code, _ = run_v4_pipeline(
        zip_path=zip_path,
        output_dir=output_dir,
        sample_limit=args.sample_limit,
        seed=args.seed,
        full=args.full,
        max_member_mb=args.max_member_mb,
        max_neighbors=args.max_neighbors,
        ingredients_path=ingredients_path,
    )
    return code


if __name__ == "__main__":
    raise SystemExit(main())
