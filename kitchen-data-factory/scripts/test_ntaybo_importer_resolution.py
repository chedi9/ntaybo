"""Regression tests for v3 importer ingredient resolution (exact + conservative fallback).

Run: python3 test_ntaybo_importer_resolution.py
"""
import importlib.util
import json
import sys
from pathlib import Path

BASE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("importer_v3", BASE / "ntaybo_archive_importer_v3.py")
imp = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = imp
spec.loader.exec_module(imp)

# The default catalogue must be the expanded one (the 20-entry file mapped ~10%).
assert imp.INGREDIENTS_PATH.name == "tunisian_ingredients_expanded.json", imp.INGREDIENTS_PATH
db = json.loads(imp.INGREDIENTS_PATH.read_text(encoding="utf-8"))
assert len(db) >= 200, len(db)
lookup = imp.build_ingredient_lookup(db)


def resolve(text):
    item, status = imp.resolve_ingredient_name(imp.normalize_text(text), lookup)
    return (item or {}).get("id"), status


# Exact stays exact and wins over fallback.
assert resolve("sugar") == ("ing_sugar", "mapped_exact_alias")
assert resolve("Eggs") == ("ing_egg", "mapped_exact_alias")

# Plurals, counts, measure words, part-of phrases -> variant.
assert resolve("beetroots") == ("ing_beetroot", "mapped_normalized_variant")
assert resolve("a couple of onions") == ("ing_onion", "mapped_normalized_variant")
assert resolve("quart of water") == ("ing_water", "mapped_normalized_variant")
assert resolve("and a half of flour") == ("ing_flour", "mapped_normalized_variant")
assert resolve("juice of a lemon") == ("ing_lemon", "mapped_normalized_variant")
assert resolve("the yolks of four eggs") == ("ing_egg", "mapped_normalized_variant")
assert resolve("ripe bananas") == ("ing_banana", "mapped_normalized_variant")

# Semantic words are never stripped: a distinct ingredient must not collapse into a generic one.
assert resolve("white sauce")[0] is None
assert resolve("brown sauce")[0] is None
assert resolve("gravy beef")[0] is None
assert resolve("pepper and salt")[0] is None  # compounds need row splitting, not guessing

# Degenerate input.
assert resolve("") == (None, "unmatched")
assert resolve("a") == (None, "unmatched")
assert resolve("of the") == (None, "unmatched")

print("ok: importer resolution tests passed")
