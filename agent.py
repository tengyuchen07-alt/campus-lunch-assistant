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
from contextvars import ContextVar
from weakref import WeakKeyDictionary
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
                    rainy_walk_limit: int | None = None,
                    list_all: bool = False, ignore_filters: bool = False) -> dict[str, Any]:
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
        effective = (SessionState().snapshot_preferences()
                     if ignore_filters else dict(preferences))
        weather = None
        # Weather is opt-in: only query when this turn explicitly supplies a rainy limit.
        if rainy_walk_limit is not None and not ignore_filters:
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
            search_args = {**effective, "list_all": True} if list_all else effective
            result = (self.search_lunch_tool(self.catalog, **search_args) if self.catalog is not None
                      else self.search_lunch_tool(**search_args))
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
the search tool preserves all non-budget preferences. A new budget replaces both
price bounds. For "預算改成 100 元以上，其他條件不變" call search_lunch(min_budget=100).
For "100 元以內" pass max_budget=100. For "100 到 200 元" pass both bounds.
When adding a bound to an existing range, pass both desired bounds.
Use clear_min_budget or clear_max_budget to remove one bound, clear_budget for both. When the user declines rice dishes, run a new search
with exclude_meal_keywords=["飯"]. Keep that filter in later searches unless
the user removes it. For "列出無條件篩選下的所有結果", call search_lunch with
list_all=true and ignore_filters=true, then list every returned item. That bypasses
saved preferences for this search only. Display items in the tool's order unless
the user explicitly asks for a different ordering. Use rainy_walk_limit only when
the user asks for a rain-dependent walking limit. After each search, explain the
effective conditions and summarize the returned restaurant names, meals, prices,
walking times, and recommendation reasons. Use the pick tool only when asked to
draw from the current results. If there are no candidates, report that and stop.
On a reset request, call reset_preferences and confirm the reset. Do not search or pick in that turn."""


def build_framework_tools(lunch_agent: LunchAgent, *, on_reset: Callable[[], None] | None = None):
    """Create typed Microsoft Agent Framework tools for one user's stateful agent."""
    from agent_framework import tool

    active_agent = _active_lunch_agent

    @tool
    async def search_lunch(
        max_budget: int | None = None,
        max_walk_minutes: int | None = None,
        diet_tags: list[str] | None = None,
        prefer_indoor: bool | None = None,
        rainy_walk_limit: int | None = None,
        clear_budget: bool = False,
        exclude_meal_keywords: list[str] | None = None,
        list_all: bool = False,
        ignore_filters: bool = False,
        min_budget: int | None = None,
        clear_min_budget: bool = False,
        clear_max_budget: bool = False,
    ) -> str:
        """Search lunch meals. Supply only preference fields the user changed.

        min_budget (minimum price), max_budget (maximum price) and max_walk_minutes
        are inclusive. Setting either price replaces the range. Supply both to keep both.
        clear_budget removes both limits. clear_min_budget and clear_max_budget
        remove just the specified limit. exclude_meal_keywords
        replaces the saved list of meal-name substrings to exclude. Pass [] to clear it.
        list_all returns every match instead of three. ignore_filters bypasses saved
        preferences for this search only. diet_tags accepts vegetarian or vegan.
        rainy_walk_limit temporarily applies a shorter walking limit when it is raining.
        """
        updates: dict[str, Any] = {}
        for key, value in (("max_walk_minutes", max_walk_minutes),
                           ("diet_tags", diet_tags),
                           ("prefer_indoor", prefer_indoor),
                           ("exclude_meal_keywords", exclude_meal_keywords)):
            if value is not None:
                updates[key] = value
        if min_budget is not None or max_budget is not None:
            updates.update(min_budget=min_budget, max_budget=max_budget)
        if clear_budget or clear_min_budget:
            updates["min_budget"] = None
        if clear_budget or clear_max_budget:
            updates["max_budget"] = None
        result = await (active_agent.get() or lunch_agent).handle_turn_async(
            "search", updates, rainy_walk_limit=rainy_walk_limit,
            list_all=list_all, ignore_filters=ignore_filters,
        )
        return json.dumps(result, ensure_ascii=False)

    @tool
    async def get_current_weather(city: str = "中壢", country_code: str = "TW") -> str:
        """Get current weather for a city. Use this when the user asks about weather."""
        handler = active_agent.get() or lunch_agent
        if handler.weather_tool is None:
            result = {"status": "error", "condition": "unknown",
                      "message": "Weather service unavailable"}
        else:
            try:
                result = handler.weather_tool(city, country_code)
            except Exception as exc:
                result = {"status": "error", "condition": "unknown", "message": str(exc)}
        return json.dumps(result, ensure_ascii=False)

    @tool
    async def pick_lunch() -> str:
        """Randomly pick one restaurant from the candidates in the latest search."""
        result = await (active_agent.get() or lunch_agent).handle_turn_async("pick")
        return json.dumps(result, ensure_ascii=False)

    @tool
    def reset_preferences() -> str:
        """Clear this user's saved lunch preferences and current candidates."""
        result = (active_agent.get() or lunch_agent).handle_turn("reset")
        if on_reset is not None:
            on_reset()
        return json.dumps(result, ensure_ascii=False)

    return [search_lunch, get_current_weather, pick_lunch, reset_preferences]


_active_lunch_agent: ContextVar[LunchAgent | None] = ContextVar("active_lunch_agent", default=None)


class LunchFrameworkSession:
    """Agent Framework conversation paired with isolated Python lunch state.

    Create one instance per user session. A reset replaces the framework conversation
    after the reset tool finishes, while preserving its user-facing reset response.
    """

    def __init__(self, chat_client: Any, lunch_agent: LunchAgent):
        from agent_framework import (
            Agent, AgentResponse, Content, Message, ResponseStream, agent_middleware, function_middleware,
        )

        handlers = WeakKeyDictionary()

        def handler_for(session):
            if session is not None and session in handlers:
                return handlers[session]
            handler = LunchAgent(
                lunch_agent.search_lunch_tool, lunch_agent.weather_tool, lunch_agent.pick_tool,
                catalog=lunch_agent.catalog, chooser=lunch_agent.chooser,
            )
            if session is not None:
                handlers[session] = handler
            return handler

        @function_middleware
        async def route_tool(context, call_next):
            token = _active_lunch_agent.set(handler_for(context.session))
            try:
                await call_next()
            finally:
                _active_lunch_agent.reset(token)

        @agent_middleware
        async def handle_control_turn(context, call_next):
            command = context.messages[-1].text.strip().strip("。！!?？") if context.messages else ""
            if command in {"重設", "重置", "重設條件", "清除條件"}:
                handler_for(context.session).handle_turn("reset")
                self._request_reset()
                text = "已重設午餐偏好與候選清單。"
            elif command in {"幫我抽一家", "抽一家", "幫我抽一間", "抽一間", "抽選"} and not handler_for(context.session).state.snapshot_candidates()[1]:
                text = "目前沒有可抽選的候選店家。請先搜尋午餐。"
            else:
                await call_next()
                return
            response = AgentResponse(messages=[Message(role="assistant", contents=[Content.from_text(text)])])
            if context.stream:
                async def updates():
                    for update in response.to_updates():
                        yield update
                context.result = ResponseStream(updates(), finalizer=AgentResponse.from_updates)
            else:
                context.result = response

        self._reset_requested = False
        self.agent = Agent(
            client=chat_client,
            name="Campus Lunch Assistant",
            description="Recommends campus lunch options using the current catalog and weather.",
            instructions=AGENT_INSTRUCTIONS,
            tools=build_framework_tools(lunch_agent, on_reset=self._request_reset),
            middleware=[handle_control_turn, route_tool],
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
