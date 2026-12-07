import importlib.util
import sys
from pathlib import Path

BASE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("harvester", BASE / "ntaybo_multisource_harvester_v2.py")
h = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = h
spec.loader.exec_module(h)

assert h.parse_duration_minutes(0) == 0
assert h.parse_duration_minutes("0") == 0
assert h.parse_duration_minutes("1 hour 30 minutes") == 90
assert h.parse_duration_minutes("PT1H30M") == 90
assert h.parse_duration_minutes("90 minutes") == 90
assert h.parse_duration_minutes(-1) is None
assert h.is_placeholder_instruction("step 1")
assert not h.is_placeholder_instruction("Cook the onions until soft.")
assert h.clean_instruction_list(["step 1", "Mix the ingredients.", "instruction 2"]) == ["Mix the ingredients."]

# Measure parser: qualitative amounts stay qualitative.
assert h.parse_quantity_measure("to taste") == (None, "to taste")
assert h.parse_quantity_measure("1/2 cup") == (0.5, "cup")

# TheMealDB builder: no invented times/servings; placeholder-only steps remain empty.
state = ([], {}, {})
meal = {
    "idMeal": "test001", "strMeal": "Test recipe", "strIngredient1": "salt",
    "strMeasure1": "to taste", "strInstructions": "step 1"
}
record = h.build_mealdb_record(meal, state)
assert record is not None
assert record["prep_minutes"] is None and record["cook_minutes"] is None and record["default_servings"] is None
assert record["steps"] == []
assert record["ingredients"][0]["quantity"] is None
assert record["ingredients"][0]["unit"] == "to taste"

# Generic dataset converter: preserve zero times, repeated source rows, and qualitative units.
state2 = ([], {}, {})
remote = {
    "_dataset_label": "Test dataset", "id": "r-1", "title": "Dataset recipe",
    "ingredients": [
        {"name": "salt", "qty": "to taste"},
        {"name": "salt", "qty": 2, "unit": "pinches"},
    ],
    "steps": ["step 1", "Stir the mixture."],
    "prep_time": "1 hour 30 minutes", "cook_minutes": 0,
}
converted = h.build_remote_dataset_record(remote, state2)
assert converted is not None
assert converted["prep_minutes"] == 90 and converted["cook_minutes"] == 0
assert len(converted["ingredients"]) == 2
assert converted["ingredients"][0]["quantity"] is None
assert converted["ingredients"][0]["unit"] == "to taste"
assert len(converted["steps"]) == 1 and converted["steps"][0]["instruction_en"] == "Stir the mixture."

print("PASS: parser, duration, placeholder, qualitative quantity, duplicate-row preservation, and no-fabrication tests")
