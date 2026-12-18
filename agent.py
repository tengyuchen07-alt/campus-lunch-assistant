"""Tool orchestration for the campus lunch assistant.

The module is framework-neutral so CLI, DevUI, or an Agent Framework front end can
share the same stateful tool handlers. A language agent should convert each turn
into the explicit action/update arguments accepted by ``handle_turn``.
"""
from __future__ import annotations

import random
import asyncio
import inspect
import json
from typing import Any, Callable

from state import SessionState


class LunchAgent:
    def __init__(self, search_lunch: Callable[..., dict[str, Any]],
                 get_current_weather: Callable[...,
                                               dict[str, Any]] | None = None,
                 pick_lunch: Callable[..., dict[str, Any]] | None = None,
                 *, state: SessionState | None = None,
                 catalog: Any = None, chooser: Callable[[list[str]], str] | None = None):
        self.search_lunch_tool = search_lunch
        self.weather_tool = get_current_weather
        self.pick_tool = pick_lunch
        self.state = state or SessionState()
        self.catalog = catalog
        self.chooser = chooser or random.choice

    def handle_turn(self, action: str = "search", updates: dict[str, Any] | None = None,
                    *, city: str = "中壢", country_code: str = "TW",
                    rainy_walk_limit: int | None = None) -> dict[str, Any]:
        """Run an explicit action: search, pick, or reset. Omitted fields persist."""
        updates = updates or {}
        if action == "reset":
            self.state.reset()
            return {"status": "ok", "action": "reset", "preferences": self.state.snapshot_preferences()}
        if action == "pick":
            return self.pick()
        if action != "search":
            return {"status": "error", "message": f"Unknown action: {action}"}

        try:
            preferences = self.state.update_preferences(
                updates) if updates else self.state.snapshot_preferences()
        except (TypeError, ValueError) as exc:
            return {"status": "error", "action": "search", "message": str(exc),
                    "preferences": self.state.snapshot_preferences()}
        effective = dict(preferences)
        weather = None
        # Weather is opt-in: only query when this turn explicitly supplies a rainy limit.
        if rainy_walk_limit is not None:
            if isinstance(rainy_walk_limit, bool) or not isinstance(rainy_walk_limit, int) or rainy_walk_limit < 0:
                return {"status": "error", "message": "rainy_walk_limit must be a non-negative integer"}
            if self.weather_tool is None:
                weather = {"status": "error", "condition": "unknown",
                           "message": "Weather service unavailable"}
            else:
                try:
                    weather = self.weather_tool(city, country_code)
                except Exception as exc:
                    weather = {"status": "error",
                               "condition": "unknown", "message": str(exc)}
            if weather.get("status") == "ok" and weather.get("condition") == "rain":
                current = effective["max_walk_minutes"]
                effective["max_walk_minutes"] = min(
                    current, rainy_walk_limit) if current is not None else rainy_walk_limit

        try:
            result = (self.search_lunch_tool(self.catalog, **effective) if self.catalog is not None
                      else self.search_lunch_tool(**effective))
        except Exception as exc:
            version = self.state.set_candidates([])
            return {"status": "error", "action": "search", "message": str(exc),
                    "preferences": preferences, "effective_conditions": effective,
                    "candidate_ids": [], "search_version": version,
                    **({"weather": weather} if weather is not None else {})}
        response = dict(result) if isinstance(result, dict) else {
            "status": "error", "message": "Invalid search result"}
        items = response.get("items", []) if response.get(
            "status") == "ok" else []
        ids = [str(item["restaurant_id"]) for item in items
               if isinstance(item, dict) and item.get("restaurant_id") is not None]
        # A failed or empty search always replaces the previous candidate set.
        version = self.state.set_candidates(ids)
        response.update({"action": "search", "preferences": preferences,
                         "effective_conditions": effective, "candidate_ids": ids,
                         "search_version": version})
        if weather is not None:
            response["weather"] = weather
        return response

    def pick(self) -> dict[str, Any]:
        version, ids = self.state.snapshot_candidates()
        if not ids:
            return {"status": "empty", "picked_id": None, "search_version": version,
                    "message": "目前沒有可抽選的候選店家。"}
        try:
            # The injected service wrapper receives only the current candidate IDs.
            result = self.pick_tool(ids) if self.pick_tool else {
                "status": "ok", "picked_id": self.chooser(ids)}
            if inspect.isawaitable(result):
                try:
                    asyncio.get_running_loop()
                except RuntimeError:
                    result = asyncio.run(result)
                else:
                    result.close()
                    raise RuntimeError(
                        "Async picker requires handle_turn_async()")
        except Exception as exc:
            return {"status": "error", "picked_id": None, "search_version": version,
                    "message": f"抽選暫時無法使用：{exc}"}
        result = dict(result)
        if result.get("status") in {"ok", "success"} and result.get("picked_id") not in ids:
            return {"status": "error", "picked_id": None, "search_version": version,
                    "message": "抽選服務回傳的店家不在目前候選中。"}
        result["search_version"] = version
        return result

    async def handle_turn_async(self, action: str = "search", updates: dict[str, Any] | None = None,
                                **kwargs: Any) -> dict[str, Any]:
        """Async entry point for clients such as the FastMCP picker."""
        if action != "pick":
            return self.handle_turn(action, updates, **kwargs)
        version, ids = self.state.snapshot_candidates()
        if not ids:
            return self.pick()
        if self.pick_tool is None:
            return self.pick()
        try:
            result = self.pick_tool(ids)
            if inspect.isawaitable(result):
                result = await result
            result = dict(result)
        except Exception as exc:
            return {"status": "error", "picked_id": None, "search_version": version,
                    "message": f"抽選暫時無法使用：{exc}"}
        if result.get("status") in {"ok", "success"} and result.get("picked_id") not in ids:
            return {"status": "error", "picked_id": None, "search_version": version,
                    "message": "抽選服務回傳的店家不在目前候選中。"}
        result["search_version"] = version
        return result


def create_agent(search_lunch: Callable[..., dict[str, Any]],
                 get_current_weather: Callable[...,
                                               dict[str, Any]] | None = None,
                 pick_lunch: Callable[..., dict[str, Any]] | None = None, **kwargs: Any) -> LunchAgent:
    """Factory used by application entry points."""
    return LunchAgent(search_lunch, get_current_weather, pick_lunch, **kwargs)


AGENT_INSTRUCTIONS = """You are a campus lunch decision assistant.
Use tools for restaurant and weather facts. Never invent restaurant details.
For follow-up searches, pass only preference fields the user explicitly changes;
the search tool preserves all other preferences. Use rainy_walk_limit only when
the user asks for a rain-dependent walking limit. After each search, explain the
effective conditions and summarize the returned restaurant names, meals, prices,
walking times, and recommendation reasons. Use the pick tool only when asked to
draw from the current results. On a reset request, call reset_preferences."""


def build_framework_tools(lunch_agent: LunchAgent, *, on_reset: Callable[[], None] | None = None):
    """Create typed Microsoft Agent Framework tools for one user's stateful agent."""
    from agent_framework import tool

    @tool
    async def search_lunch(
        max_budget: int | None = None,
        max_walk_minutes: int | None = None,
        diet_tags: list[str] | None = None,
        prefer_indoor: bool | None = None,
        rainy_walk_limit: int | None = None,
    ) -> str:
        """Search up to three lunch meals. Supply only preference fields the user changed.

        max_budget and max_walk_minutes are inclusive. diet_tags accepts vegetarian or
        vegan. rainy_walk_limit checks current weather and temporarily applies a shorter
        walking limit only when it is raining.
        """
        updates: dict[str, Any] = {}
        for key, value in (("max_budget", max_budget),
                           ("max_walk_minutes", max_walk_minutes),
                           ("diet_tags", diet_tags),
                           ("prefer_indoor", prefer_indoor)):
            if value is not None:
                updates[key] = value
        result = await lunch_agent.handle_turn_async(
            "search", updates, rainy_walk_limit=rainy_walk_limit
        )
        return json.dumps(result, ensure_ascii=False)

    @tool
    async def get_current_weather(city: str = "中壢", country_code: str = "TW") -> str:
        """Get current weather for a city. Use this when the user asks about weather."""
        if lunch_agent.weather_tool is None:
            result = {"status": "error", "condition": "unknown",
                      "message": "Weather service unavailable"}
        else:
            try:
                result = lunch_agent.weather_tool(city, country_code)
            except Exception as exc:
                result = {"status": "error", "condition": "unknown", "message": str(exc)}
        return json.dumps(result, ensure_ascii=False)

    @tool
    async def pick_lunch() -> str:
        """Randomly pick one restaurant from the candidates in the latest search."""
        result = await lunch_agent.handle_turn_async("pick")
        return json.dumps(result, ensure_ascii=False)

    @tool
    def reset_preferences() -> str:
        """Clear this user's saved lunch preferences and current candidates."""
        result = lunch_agent.handle_turn("reset")
        if on_reset is not None:
            on_reset()
        return json.dumps(result, ensure_ascii=False)

    return [search_lunch, get_current_weather, pick_lunch, reset_preferences]


class LunchFrameworkSession:
    """Agent Framework conversation paired with isolated Python lunch state.

    Create one instance per user session. A reset replaces the framework conversation
    after the reset tool finishes, while preserving its user-facing reset response.
    """

    def __init__(self, chat_client: Any, lunch_agent: LunchAgent):
        from agent_framework import Agent

        self._reset_requested = False
        self.agent = Agent(
            client=chat_client,
            name="Campus Lunch Assistant",
            description="Recommends campus lunch options using the current catalog and weather.",
            instructions=AGENT_INSTRUCTIONS,
            tools=build_framework_tools(lunch_agent, on_reset=self._request_reset),
        )
        self.session = self.agent.create_session()

    def _request_reset(self) -> None:
        self._reset_requested = True

    async def run(self, message: str):
        """Run one user turn, retaining conversation history until reset."""
        response = await self.agent.run(message, session=self.session)
        if self._reset_requested:
            self.session = self.agent.create_session()
            self._reset_requested = False
        return response


def create_framework_session(chat_client: Any, catalog_path: str | None = None) -> LunchFrameworkSession:
    """Wire the project's catalog, weather API, and FastMCP client into one session."""
    from catalog import load_catalog
    from lunch_tool import DEFAULT_CATALOG, search_lunch as search_catalog
    from mcp_client import pick_lunch as pick_from_mcp
    from weather_tool import get_current_weather

    catalog = load_catalog(catalog_path or DEFAULT_CATALOG)
    lunch_agent = LunchAgent(
        search_catalog,
        get_current_weather,
        pick_from_mcp,
        catalog=catalog,
    )
    return LunchFrameworkSession(chat_client, lunch_agent)
