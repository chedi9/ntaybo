import importlib.util
import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "kitchen-data-factory" / "scripts" / "ingredient_resolution.py"
spec = importlib.util.spec_from_file_location("ingredient_resolution", MODULE_PATH)
resolver = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = resolver
spec.loader.exec_module(resolver)


class TestCollisionSafeIngredientResolver(unittest.TestCase):
    def test_unique_alias_resolves(self):
        records = [
            {"id": "ing_salt", "canonical_name": "salt", "aliases": ["table salt"]}
        ]
        index = resolver.build_catalogue_index(records)
        result = index.resolve_exact("TABLE SALT")
        self.assertEqual(result.status, "matched")
        self.assertEqual(result.ingredient["id"], "ing_salt")

    def test_cross_id_alias_is_quarantined(self):
        records = [
            {"id": "ing_green_pepper", "canonical_name": "green_pepper", "aliases": ["piment"]},
            {"id": "ing_chili", "canonical_name": "chili", "aliases": ["piment"]},
        ]
        index = resolver.build_catalogue_index(records)
        self.assertNotIn("piment", index.safe_lookup)
        result = index.resolve_exact("piment")
        self.assertEqual(result.status, "ambiguous")
        self.assertEqual(set(result.as_dict()["candidate_ids"]), {"ing_green_pepper", "ing_chili"})

    def test_same_id_duplicate_alias_is_not_a_collision(self):
        records = [
            {"id": "ing_salt", "canonical_name": "salt", "aliases": ["SALT", "table salt"]}
        ]
        index = resolver.build_catalogue_index(records)
        self.assertEqual(index.collisions, {})
        self.assertEqual(index.resolve_exact("salt").status, "matched")

    def test_duplicate_ids_are_reported(self):
        records = [
            {"id": "ing_salt", "canonical_name": "salt"},
            {"id": "ing_salt", "canonical_name": "sea_salt"},
        ]
        index = resolver.build_catalogue_index(records)
        self.assertIn("duplicate_id", [issue["code"] for issue in index.validation["issues"]])
        self.assertEqual(index.resolve_exact("salt").status, "ambiguous")
        self.assertEqual(index.resolve_exact("salt").reason, "catalogue_has_structural_validation_errors")

    def test_missing_identity_fields_are_reported(self):
        index = resolver.build_catalogue_index([{"aliases": ["salt"]}])
        codes = [issue["code"] for issue in index.validation["issues"]]
        self.assertIn("missing_id", codes)
        self.assertIn("missing_canonical_name", codes)

    def test_unknown_alias_stays_unmatched(self):
        index = resolver.build_catalogue_index([
            {"id": "ing_salt", "canonical_name": "salt"}
        ])
        self.assertEqual(index.resolve_exact("fat").status, "unmatched")


    def test_unicode_accents_and_arabic_are_preserved(self):
        self.assertEqual(resolver.normalize_alias("Huile d’olive"), "huile dolive")
        self.assertEqual(resolver.normalize_alias("زَيْت زَيْتُون"), "زيت زيتون")
        index = resolver.build_catalogue_index([
            {"id": "ing_oil", "canonical_name": "olive_oil", "aliases": ["زيت زيتون"]}
        ])
        self.assertEqual(index.resolve_exact("زَيْت زَيْتُون").status, "matched")

    def test_arabic_alias_collision_is_quarantined(self):
        records = [
            {"id": "ing_coriander", "canonical_name": "coriander", "aliases": ["قصبر"]},
            {"id": "ing_cilantro", "canonical_name": "cilantro", "aliases": ["قصبر"]},
        ]
        index = resolver.build_catalogue_index(records)
        self.assertNotIn("قصبر", index.safe_lookup)
        self.assertEqual(index.resolve_exact("قصبر").status, "ambiguous")

if __name__ == "__main__":
    unittest.main()
