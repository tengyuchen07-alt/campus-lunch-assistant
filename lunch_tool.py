"""Deterministic lunch search and Microsoft Agent Framework integration."""
from dataclasses import asdict
from pathlib import Path
from typing import Iterable

from catalog import DIET_TAGS, Restaurant, load_catalog

DEFAULT_CATALOG = Path(__file__).resolve().parent / "data" / "restaurants.csv"


def search_lunch(
    restaurants: Iterable[Restaurant],
    *,
    min_budget: int | None = None,
    max_budget: int | None = None,
    max_walk_minutes: int | None = None,
    diet_tags: list[str] | None = None,
    prefer_indoor: bool = False,
    exclude_meal_keywords: list[str] | None = None,
    list_all: bool = False,
) -> dict:
    """Return the top three or all qualifying meals, plus the total count."""
    for field, value in (("min_budget", min_budget), ("max_budget", max_budget), ("max_walk_minutes", max_walk_minutes)):
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError(f"{field} 必須是非負整數或空值")
    if min_budget is not None and max_budget is not None and min_budget > max_budget:
        raise ValueError("最低預算不可高於最高預算")
    if type(prefer_indoor) is not bool:
        raise ValueError("prefer_indoor 必須是布林值")
    if diet_tags is not None and (
        not isinstance(diet_tags, list) or any(not isinstance(tag, str) for tag in diet_tags)
    ):
        raise ValueError("diet_tags 必須是文字清單")
    required_tags = set(tag.strip().lower() for tag in (diet_tags or []))
    if required_tags - DIET_TAGS:
        raise ValueError(f"diet_tags 僅接受 {', '.join(sorted(DIET_TAGS))}")
    excluded = [word.strip().casefold() for word in (exclude_meal_keywords or []) if word.strip()]
    matches = [
        entry for entry in restaurants
        if (min_budget is None or entry.price_twd >= min_budget)
        and (max_budget is None or entry.price_twd <= max_budget)
        and (max_walk_minutes is None or entry.walk_minutes <= max_walk_minutes)
        and required_tags.issubset(entry.diet_tags)
        and not any(word in entry.meal_name.casefold() for word in excluded)
    ]
    matches.sort(key=lambda entry: (
        prefer_indoor and not entry.indoor_seating,
        entry.walk_minutes, entry.price_twd, entry.restaurant_id,
    ))
    items = []
    for entry in (matches if list_all else matches[:3]):
        item = asdict(entry)
        item["diet_tags"] = list(entry.diet_tags)
        items.append(item)
    return {
        "status": "ok",
        "conditions": {
            "min_budget": min_budget,
            "max_budget": max_budget,
            "max_walk_minutes": max_walk_minutes,
            "diet_tags": sorted(required_tags),
            "prefer_indoor": prefer_indoor,
        },
        "total_matches": len(matches),
        "items": items,
    }


def build_search_tool(path: str | Path = DEFAULT_CATALOG):
    """Build the tool to pass to an Agent's tools list."""
    from agent_framework import tool

    @tool(name="search_lunch", description="依預算、步行分鐘和飲食標籤搜尋最多三個午餐選項")
    def agent_search(
        max_budget: int | None = None,
        max_walk_minutes: int | None = None,
        diet_tags: list[str] | None = None,
        prefer_indoor: bool = False,
        min_budget: int | None = None,
    ) -> dict:
        try:
            return search_lunch(
                load_catalog(path),
                min_budget=min_budget,
                max_budget=max_budget,
                max_walk_minutes=max_walk_minutes,
                diet_tags=diet_tags,
                prefer_indoor=prefer_indoor,
            )
        except (OSError, ValueError) as error:
            return {"status": "error", "message": str(error), "total_matches": 0, "items": []}

    return agent_search
