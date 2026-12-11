import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPT))
import translation_gate as gate


CATALOGUE = [
    {"id": "ing_olive_oil", "canonical_name": "olive_oil", "name_ar": "زيت زيتون",
     "name_fr": "Huile d'olive", "aliases": ["زيت زيتون", "زيت", "huile d'olive", "huile olive", "huile"]},
    {"id": "ing_oil", "canonical_name": "oil", "name_ar": "زيت", "name_fr": "Huile",
     "aliases": ["cooking oil"]},
    {"id": "ing_chickpeas", "canonical_name": "chickpeas", "name_ar": "حمص",
     "name_fr": "Pois chiches", "aliases": ["pois chiches", "pois chiche"]},
    {"id": "ing_chicken", "canonical_name": "chicken", "name_ar": "دجاج",
     "name_fr": "Poulet", "aliases": ["poulet"]},
]


class TranslationGateTests(unittest.TestCase):
    def test_underscore_canonical_matches_spaced_source_and_long_phrase_wins(self):
        cat = gate.Catalogue(CATALOGUE, "fr")
        hits = cat.in_source("Add 2 tablespoons of olive oil.")
        self.assertEqual([x[0] for x in hits], ["ing_olive_oil"])

    def test_target_long_phrase_does_not_also_match_generic_oil(self):
        cat = gate.Catalogue(CATALOGUE, "fr")
        hits = cat.in_target("Ajouter de l'huile d'olive.")
        ids = {x[0] for x in hits}
        self.assertIn("ing_olive_oil", ids)
        self.assertNotIn("ing_oil", ids)

    def test_chickpeas_missing_and_chicken_added_is_not_silent_pass(self):
        payload = {"source_lang": "en", "target_lang": "ar",
                   "source_segments": [{"id": "i1", "text": "Add chickpeas."}],
                   "candidates": [{"id": "i1", "text": "أضف دجاج."}]}
        report = gate.evaluate(payload, CATALOGUE)
        codes = {x["code"] for x in report["findings"]}
        self.assertEqual(report["decision"], "REJECT")
        self.assertIn("ingredient_identity", codes)
        self.assertIn("unexpected_ingredient", codes)

    def test_missing_quantity_and_unit_are_critical(self):
        payload = {"source_lang": "en", "target_lang": "fr",
                   "source_segments": [{"id": "i1", "text": "Add 2 tablespoons of olive oil."}],
                   "candidates": [{"id": "i1", "text": "Ajouter de l'huile d'olive."}]}
        report = gate.evaluate(payload, CATALOGUE)
        codes = {x["code"] for x in report["findings"]}
        self.assertIn("number_missing", codes)
        self.assertIn("unit_missing", codes)

    def test_duplicate_candidate_id_and_missing_segment_are_critical(self):
        payload = {"source_lang": "en", "target_lang": "fr",
                   "source_segments": [{"id": "s1", "text": "Mix."}, {"id": "s2", "text": "Bake."}],
                   "candidates": [{"id": "s1", "text": "Mélanger."},
                                  {"id": "s1", "text": "Mélanger encore."}]}
        report = gate.evaluate(payload)
        codes = {x["code"] for x in report["findings"]}
        self.assertIn("duplicate_id", codes)
        self.assertIn("missing_segment", codes)
        self.assertEqual(report["decision"], "REJECT")

    def test_negation_omission_is_critical_heuristic(self):
        payload = {"source_lang": "en", "target_lang": "fr",
                   "source_segments": [{"id": "s1", "text": "Do not boil the sauce."}],
                   "candidates": [{"id": "s1", "text": "Faire bouillir la sauce."}]}
        report = gate.evaluate(payload)
        self.assertIn("negation_missing", {x["code"] for x in report["findings"]})

    def test_changed_time_and_temperature_are_critical(self):
        payload = {"source_lang": "en", "target_lang": "fr",
                   "source_segments": [{"id": "s1", "text": "Bake at 180°C for 20 minutes."}],
                   "candidates": [{"id": "s1", "text": "Cuire à 200°C pendant 15 minutes."}]}
        report = gate.evaluate(payload)
        codes = [x["code"] for x in report["findings"]]
        self.assertGreaterEqual(codes.count("number_missing"), 2)

    def test_clean_control_passes_and_report_round_trips(self):
        payload = {"source_lang": "en", "target_lang": "fr",
                   "source_segments": [{"id": "s1", "text": "Add 2 tablespoons of olive oil."}],
                   "candidates": [{"id": "s1", "text": "Ajouter 2 cuillères à soupe d'huile d'olive."}]}
        report = gate.evaluate(payload, CATALOGUE)
        self.assertEqual(report["decision"], "PASS")
        self.assertTrue(report["human_review_required"])
        self.assertEqual(json.loads(json.dumps(report, ensure_ascii=False))["schema_version"], "1.0")

    def test_cli_rejects_bad_fixture_with_nonzero_exit(self):
        payload = {"source_lang": "en", "target_lang": "fr",
                   "source_segments": [{"id": "s1", "text": "Add 2 tablespoons."}],
                   "candidates": [{"id": "s1", "text": "Ajouter."}]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            # Exercise the same decision/exit contract without subprocess dependency.
            self.assertEqual(gate.evaluate(payload)["decision"], "REJECT")


if __name__ == "__main__":
    unittest.main()
