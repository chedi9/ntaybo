"""Regression tests for v3 importer ingredient resolution.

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


def phrase(text):
    return [(c.item["id"], c.status) for c in imp.resolve_ingredient_phrase(text, lookup)]


def one(text):
    comps = phrase(text)
    return comps[0] if len(comps) == 1 else (None, comps)


EXACT, VARIANT = "mapped_exact_alias", "mapped_normalized_variant"
ALT, PART = "mapped_first_alternative", "mapped_compound_part"

# --- exact stays exact
assert one("sugar") == ("ing_sugar", EXACT)
assert one("Eggs") == ("ing_egg", EXACT)

# --- tier 2: plurals, counts, measure words, state words, part-of, trailing clauses
assert one("beetroots") == ("ing_beetroot", VARIANT)
assert one("a couple of onions") == ("ing_onion", VARIANT)
assert one("quart of water") == ("ing_water", VARIANT)
assert one("and a half of flour") == ("ing_flour", VARIANT)
assert one("ripe bananas") == ("ing_banana", VARIANT)
assert one("juice of a lemon") == ("ing_lemon_juice", VARIANT)
assert one("juice of one or two lemons") == ("ing_lemon_juice", VARIANT)
assert one("the yolks of four eggs") == ("ing_egg_yolk", VARIANT)
assert one("yolks of two or three eggs") == ("ing_egg_yolk", VARIANT)
assert one("whites of twelve eggs") == ("ing_egg_white", VARIANT)
assert one("egg whites stiffly beaten") == ("ing_egg_white", VARIANT)
assert one("eggs whites and yolks beaten separately") == ("ing_egg", VARIANT)
assert one("butter the size of an egg") == ("ing_butter", VARIANT)
assert one("pike weighing 1 1 2 kg") == ("ing_pike", VARIANT)
assert one("a bunch of sweet herbs") == ("ing_fine_herbs", VARIANT)

# --- tier 3: only the FIRST alternative may map
assert one("butter or margarine") == ("ing_butter", ALT)
assert one("cream or milk") == ("ing_cream", ALT)
assert phrase("cinnamon water or lemon") == []          # first option unknown -> stay unmatched
assert phrase("puree of chicory celery or turnips") == []
assert phrase("custard or cream") == []

# --- tier 4: compounds become one component per part
assert phrase("salt and pepper") == [("ing_salt", PART), ("ing_black_pepper", PART)]
assert phrase("Pepper and Salt") == [("ing_black_pepper", PART), ("ing_salt", PART)]
assert phrase("salt, white pepper") == [("ing_salt", PART), ("ing_white_pepper", PART)]
assert phrase("a bouquet of parsley and chives") == [("ing_parsley", PART), ("ing_chives", PART)]
assert phrase("thickening of butter and flour") == [("ing_butter", PART), ("ing_flour", PART)]
assert phrase("orange and lemon peel") == []             # "peel" is shared: never invent "orange"

# --- real names from the full remap report (v2 audit fixes)
for text, want in (("tsk salt","ing_salt"),("hg lard","ing_lard"),("loth sugar","ing_sugar"),
                   ("cuartillos of milk","ing_milk"),("parts water","ing_water"),
                   ("grains cayenne","ing_cayenne"),("sheets gelatin","ing_gelatine"),
                   ("head of celery","ing_celery"),("peppers","ing_pepper"),
                   ("white or red wine","ing_white_wine"),("hot fat","ing_fat"),
                   ("allspice berries","ing_allspice")):
    assert [c[0] for c in phrase(text)] == [want], (text, phrase(text))
assert phrase("lemon or orange peel")[0][0] == "ing_lemon_zest"
assert phrase("garlic, one clove") == []                 # quantity fragment, not a clove-spice part
assert phrase("white") == []                             # lone "white" is never egg white

# --- safety: identity-changing words are never stripped
for text in ("sweet potatoes", "hot pepper", "white sauce", "brown sauce", "gravy beef"):
    assert phrase(text) == [], (text, phrase(text))

# --- degenerate input
for text in ("", "a", "of the", "or", "and"):
    assert phrase(text) == [], (text, phrase(text))

# --- weighted regression on REAL unmatched names from the full 54,843-recipe run
fixture = (BASE.parent / "tests" / "fixtures" / "archive_real_unmatched_names.tsv").read_text(encoding="utf-8")
groups = {"top": [0, 0], "compound": [0, 0], "long": [0, 0]}
for line in fixture.splitlines():
    if not line or line.startswith("#"):
        continue
    group, count, name = line.split("\t")
    groups[group][1] += int(count)
    if imp.resolve_ingredient_phrase(name, lookup):
        groups[group][0] += int(count)
# "long" floor is deliberately below the 86.5% seen before first-alternative-only: precision over recall.
floor = {"top": 0.985, "compound": 0.95, "long": 0.83}
for group, (hit, total) in groups.items():
    rate = hit / total
    print(f"  real-name resolution {group:8} {hit:>7,}/{total:<7,} = {rate:.1%} (floor {floor[group]:.1%})")
    assert rate >= floor[group], (group, rate)

print("ok: importer resolution tests passed")
