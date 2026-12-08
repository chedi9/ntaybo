import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from services.api.app.main import app  # noqa: E402


class TestCookingAssistantVerticalSlice(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_root_endpoint(self) -> None:
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["docs"], "/docs")
        self.assertEqual(body["health"], "/api/v1/health")

    def test_health_check(self) -> None:
        resp = self.client.get("/api/v1/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "ok")

    def test_ingredient_search_tunisian_dialect(self) -> None:
        # "عظم" is Tunisian Arabic for eggs
        resp = self.client.get("/api/v1/ingredients", params={"q": "عظم"})
        self.assertEqual(resp.status_code, 200)
        ids = [item["id"] for item in resp.json()["items"]]
        self.assertIn("ing_egg", ids)

    def test_parse_arabic_text_with_dialect(self) -> None:
        resp = self.client.post(
            "/api/v1/ingredients/parse-text",
            json={"text": "عندي شوية بطاطا وعظم وطماطم"},
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["requires_confirmation"])
        ids = {c["ingredient_id"] for c in data["candidates"]}
        self.assertEqual(ids, {"ing_potato", "ing_egg", "ing_tomato"})

    def test_parse_french_text(self) -> None:
        resp = self.client.post(
            "/api/v1/ingredients/parse-text",
            json={"text": "Il me reste du poulet, des oeufs et un peu de fromage."},
        )
        self.assertEqual(resp.status_code, 200)
        ids = {c["ingredient_id"] for c in resp.json()["candidates"]}
        self.assertEqual(ids, {"ing_chicken", "ing_egg", "ing_cheese"})

    def test_match_recipes_cook_now_and_almost_ready(self) -> None:
        resp = self.client.post(
            "/api/v1/recipes/match",
            json={
                "ingredient_ids": [
                    "ing_pasta",
                    "ing_tuna",
                    "ing_harissa",
                    "ing_tomato_paste",
                    "ing_olive_oil",
                    "ing_salt",
                ],
                "max_missing": 2,
            },
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        cook_now_ids = {r["recipe_id"] for r in data["you_can_cook_now"]}
        self.assertIn("rec_makrouna_harissa_ton", cook_now_ids)

    def test_strict_allergy_exclusion_before_ranking(self) -> None:
        resp = self.client.post(
            "/api/v1/recipes/match",
            json={
                "ingredient_ids": [
                    "ing_pasta",
                    "ing_tuna",
                    "ing_harissa",
                    "ing_tomato_paste",
                    "ing_olive_oil",
                    "ing_salt",
                    "ing_egg",
                    "ing_chicken",
                ],
                "excluded_allergens": ["fish", "eggs"],
                "max_missing": 2,
            },
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        all_returned = data["you_can_cook_now"] + data["almost_ready"]
        for rec in all_returned:
            self.assertNotIn("fish", rec["allergens"])
            self.assertNotIn("eggs", rec["allergens"])

    def test_recipe_detail_lists_allergens(self) -> None:
        resp = self.client.get("/api/v1/recipes/rec_makrouna_harissa_ton")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["allergens"], ["fish", "gluten"])

    def test_category_browsing_respects_allergen_exclusion(self) -> None:
        everything = self.client.get("/api/v1/recipes").json()["items"]
        resp = self.client.get("/api/v1/recipes", params={"exclude_allergens": "eggs,fish"})
        self.assertEqual(resp.status_code, 200)
        items = resp.json()["items"]
        self.assertLess(len(items), len(everything))
        for recipe in items:
            detail = self.client.get(f"/api/v1/recipes/{recipe['id']}").json()
            self.assertFalse({"eggs", "fish"} & set(detail["allergens"]))


if __name__ == "__main__":
    unittest.main()
