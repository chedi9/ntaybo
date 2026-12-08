import importlib.util
import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
IMPORTER_PATH = REPO_ROOT / "kitchen-data-factory" / "scripts" / "ntaybo_archive_importer_v3.py"
FIXTURE_PATH = REPO_ROOT / "kitchen-data-factory" / "tests" / "fixtures" / "archive_ingredient_resolution_cases.json"

spec = importlib.util.spec_from_file_location("ntaybo_archive_importer_v3", IMPORTER_PATH)
importer = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = importer
spec.loader.exec_module(importer)


class TestArchiveIngredientResolutionBaseline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixtures = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))

    def test_fixture_set_is_dq1_1_and_nonempty(self):
        self.assertEqual(self.fixtures["milestone"], "DQ1.1")
        self.assertGreaterEqual(len(self.fixtures["cases"]), 10)

    def test_current_v3_parser_matches_recorded_baseline(self):
        for case in self.fixtures["cases"]:
            with self.subTest(case=case["id"]):
                parsed = importer.parse_ingredient(case["source"])
                for field, expected in case["baseline"].items():
                    self.assertEqual(parsed.get(field), expected)

    def test_alias_lookup_is_normalized_and_deterministic(self):
        catalogue = [
            {
                "id": "ing_salt",
                "canonical_name": "salt",
                "aliases": ["table salt", "sal (salt)"],
            }
        ]
        lookup = importer.build_ingredient_lookup(catalogue)
        self.assertEqual(lookup[importer.normalize_text("TABLE SALT")]["id"], "ing_salt")
        self.assertEqual(lookup[importer.normalize_text("sal (salt)")]["id"], "ing_salt")

    def test_ambiguous_terms_are_not_invented_as_catalogue_matches(self):
        catalogue = [{"id": "ing_pork_fat", "canonical_name": "pork_fat", "aliases": ["pork fat"]}]
        lookup = importer.build_ingredient_lookup(catalogue)
        self.assertNotIn(importer.normalize_text("fat"), lookup)


if __name__ == "__main__":
    unittest.main()
