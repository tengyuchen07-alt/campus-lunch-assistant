import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from catalog import load_catalog
from lunch_tool import search_lunch

HEADER = "restaurant_id,name,meal_name,price_twd,walk_minutes,diet_tags,indoor_seating\n"
SAMPLE = Path(__file__).resolve().parents[1] / "data" / "restaurants.example.csv"


class LunchTests(unittest.TestCase):
    def test_budget_distance_and_diet(self):
        result = search_lunch(
            load_catalog(SAMPLE),
            max_budget=100,
            max_walk_minutes=5,
            diet_tags=["vegetarian"],
        )
        self.assertEqual(result["total_matches"], 3)
        self.assertEqual([item["restaurant_id"] for item in result["items"]], ["R005", "R001", "R004"])


    def test_real_export_supports_uppercase_booleans(self):
        rows = load_catalog(SAMPLE.with_name("restaurants.csv"))
        self.assertEqual(rows[0].name, "好食廚房")
        self.assertTrue(rows[0].indoor_seating)
        self.assertFalse(rows[2].indoor_seating)
        self.assertEqual(len(rows), 6)

    def test_corrupted_names_and_duplicate_ids_are_rejected(self):
        valid = "R1,小店,午餐,100,5,vegetarian,TRUE\n"
        samples = [
            ("R1,????,午餐,100,5,,TRUE\n", "第 2 行.*name"),
            (valid + valid, "第 3 行.*restaurant_id"),
            ("R1,小店,午餐,-1,5,,TRUE\n", "第 2 行.*price_twd"),
        ]
        with TemporaryDirectory() as directory:
            path = Path(directory) / "catalog.csv"
            for content, error in samples:
                with self.subTest(error=error):
                    path.write_text(HEADER + content, encoding="utf-8-sig")
                    with self.assertRaisesRegex(ValueError, error):
                        load_catalog(path)

    def test_indoor_preference_and_empty_result(self):
        catalog = load_catalog(SAMPLE)
        result = search_lunch(catalog, max_budget=100, prefer_indoor=True)
        self.assertEqual(result["total_matches"], 4)
        self.assertEqual([item["restaurant_id"] for item in result["items"]], ["R001", "R002", "R005"])
        result = search_lunch(catalog, max_budget=0)
        self.assertEqual(result["total_matches"], 0)
        self.assertEqual(result["items"], [])
