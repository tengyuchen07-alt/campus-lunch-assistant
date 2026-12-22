import unittest

from agent import LunchAgent, build_framework_tools
from catalog import load_catalog
from lunch_tool import search_lunch


CATALOG = load_catalog("data/restaurants.example.csv")


class LunchAgentTests(unittest.TestCase):
    def make_agent(self, **kwargs):
        return LunchAgent(search_lunch, catalog=CATALOG, **kwargs)

    def test_follow_up_changes_only_walk_limit(self):
        agent = self.make_agent()
        first = agent.handle_turn(updates={"max_budget": 100, "diet_tags": ["vegetarian"]})
        second = agent.handle_turn(updates={"max_walk_minutes": 5})
        self.assertEqual(first["status"], "ok")
        self.assertEqual(second["preferences"], {
            "min_budget": None, "max_budget": 100, "max_walk_minutes": 5,
            "diet_tags": ["vegetarian"], "prefer_indoor": False,
        })
        self.assertTrue(all(item["price_twd"] <= 100 and "vegetarian" in item["diet_tags"]
                            and item["walk_minutes"] <= 5 for item in second["items"]))

    def test_rain_limit_is_temporary_and_uses_smaller_limit(self):
        agent = self.make_agent(get_current_weather=lambda *_: {
            "status": "ok", "condition": "rain", "message": "rain"
        })
        result = agent.handle_turn(updates={"max_walk_minutes": 8}, rainy_walk_limit=5)
        self.assertEqual(result["effective_conditions"]["max_walk_minutes"], 5)
        self.assertEqual(agent.state.snapshot_preferences()["max_walk_minutes"], 8)

    def test_failed_search_clears_candidates_and_pick_returns_empty(self):
        calls = 0

        def search(**conditions):
            nonlocal calls
            calls += 1
            return ({"status": "ok", "items": [{"restaurant_id": "R1"}]}
                    if calls == 1 else {"status": "ok", "items": [], "total_matches": 0})

        agent = LunchAgent(search)
        agent.handle_turn()
        result = agent.handle_turn(updates={"max_budget": 0})
        self.assertEqual(result["candidate_ids"], [])
        self.assertEqual(agent.handle_turn("pick")["status"], "empty")

    def test_reset_clears_preferences_and_candidates(self):
        agent = self.make_agent()
        agent.handle_turn(updates={"max_budget": 100})
        result = agent.handle_turn("reset")
        self.assertEqual(result["preferences"]["max_budget"], None)
        self.assertEqual(agent.state.snapshot_candidates()[1], [])
        self.assertEqual(agent.handle_turn("pick")["status"], "empty")

    def test_picker_receives_only_current_ids_and_rejects_stale_result(self):
        seen = []

        def picker(ids):
            seen.extend(ids)
            return {"status": "success", "picked_id": "stale"}

        agent = LunchAgent(search_lunch, pick_lunch=picker, catalog=CATALOG)
        result = agent.handle_turn()
        picked = agent.handle_turn("pick")
        self.assertEqual(seen, result["candidate_ids"])
        self.assertEqual(picked["status"], "error")
        self.assertEqual(picked["search_version"], result["search_version"])


class FrameworkToolTests(unittest.IsolatedAsyncioTestCase):
    async def test_budget_bounds(self):
        import json

        agent = LunchAgent(search_lunch, catalog=load_catalog("data/restaurants.csv"))
        search = build_framework_tools(agent)[0].func
        await search(max_budget=90, max_walk_minutes=10)
        result = json.loads(await search(min_budget=100))
        self.assertEqual(result["candidate_ids"], ["R002", "R006"])
        self.assertEqual(result["preferences"]["max_walk_minutes"], 10)
        self.assertIsNone(result["preferences"]["max_budget"])
        self.assertEqual(json.loads(await search(min_budget=100, max_budget=100))["candidate_ids"], ["R006"])
        self.assertEqual(json.loads(await search(min_budget=101, max_budget=100))["status"], "error")
        self.assertEqual(json.loads(await search())["candidate_ids"], ["R006"])
        self.assertEqual(json.loads(await search(clear_min_budget=True))["total_matches"], 4)
        await search(min_budget=100)
        self.assertEqual(json.loads(await search(clear_budget=True))["total_matches"], 5)

    async def test_clear_budget_exclude_rice_and_list_unfiltered_catalog(self):
        import json

        catalog = load_catalog("data/restaurants.csv")
        agent = LunchAgent(search_lunch, catalog=catalog)
        search = build_framework_tools(agent)[0].func
        await search(max_budget=200, max_walk_minutes=10)
        filtered = json.loads(await search(exclude_meal_keywords=["飯"]))
        later = json.loads(await search(clear_budget=True))
        self.assertEqual(filtered["candidate_ids"], ["R003", "R002", "R005"])
        self.assertIsNone(later["preferences"]["max_budget"])
        self.assertEqual(later["preferences"]["max_walk_minutes"], 10)
        self.assertEqual(later["candidate_ids"], filtered["candidate_ids"])
        self.assertEqual(later["total_matches"], 4)

        all_rows = json.loads(await search(list_all=True, ignore_filters=True))
        self.assertEqual(all_rows["total_matches"], 6)
        self.assertEqual(all_rows["candidate_ids"], ["R003", "R002", "R001", "R005", "R006", "R004"])
        self.assertEqual(all_rows["preferences"]["exclude_meal_keywords"], ["飯"])
        self.assertEqual(json.loads(await search())["candidate_ids"], filtered["candidate_ids"])

    async def test_tools_register_and_preserve_multi_turn_state(self):
        picker_inputs = []

        async def picker(ids):
            picker_inputs.append(list(ids))
            return {"status": "success", "picked_id": ids[0]}

        lunch_agent = LunchAgent(search_lunch, pick_lunch=picker, catalog=CATALOG)
        tools = build_framework_tools(lunch_agent)
        self.assertEqual([tool.name for tool in tools], [
            "search_lunch", "get_current_weather", "pick_lunch", "reset_preferences"
        ])
        self.assertTrue(all(tool.description for tool in tools))

        await tools[0].func(max_budget=100, diet_tags=["vegetarian"])
        narrowed = await tools[0].func(max_walk_minutes=5)
        import json
        narrowed = json.loads(narrowed)
        self.assertEqual(narrowed["preferences"]["max_budget"], 100)
        self.assertEqual(narrowed["preferences"]["diet_tags"], ["vegetarian"])
        self.assertEqual(narrowed["preferences"]["max_walk_minutes"], 5)

        picked = json.loads(await tools[2].func())
        self.assertEqual(picker_inputs, [narrowed["candidate_ids"]])
        self.assertEqual(picked["picked_id"], narrowed["candidate_ids"][0])

        reset = json.loads(tools[3].func())
        self.assertEqual(reset["action"], "reset")
        self.assertEqual(lunch_agent.state.snapshot_candidates()[1], [])


if __name__ == "__main__":
    unittest.main()
