"""Per-session state for the campus lunch assistant."""
from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock
from typing import Any


PREFERENCE_FIELDS = ("min_budget", "max_budget", "max_walk_minutes", "diet_tags", "prefer_indoor", "exclude_meal_keywords")


@dataclass
class SessionState:
    """Preferences and the exact candidate set belonging to the latest search."""

    preferences: dict[str, Any] = field(default_factory=lambda: {
        "min_budget": None, "max_budget": None,
        "max_walk_minutes": None,
        "diet_tags": [],
        "prefer_indoor": False,
    })
    candidate_ids: list[str] = field(default_factory=list)
    search_version: int = 0
    _lock: RLock = field(default_factory=RLock, repr=False, compare=False)

    def update_preferences(self, updates: dict[str, Any]) -> dict[str, Any]:
        unknown = set(updates) - set(PREFERENCE_FIELDS)
        if unknown:
            raise ValueError(f"Unknown preference field(s): {', '.join(sorted(unknown))}")
        validated = validate_preferences(updates)
        with self._lock:
            merged = {**self.preferences, **validated}
            low, high = merged["min_budget"], merged["max_budget"]
            if low is not None and high is not None and low > high:
                raise ValueError("最低預算不可高於最高預算")
            self.preferences.update(validated)
            return self.snapshot_preferences()

    def snapshot_preferences(self) -> dict[str, Any]:
        with self._lock:
            return {key: list(value) if isinstance(value, list) else value
                    for key, value in self.preferences.items()}

    def set_candidates(self, candidate_ids: list[str]) -> int:
        with self._lock:
            self.search_version += 1
            self.candidate_ids = list(dict.fromkeys(candidate_ids))
            return self.search_version

    def snapshot_candidates(self) -> tuple[int, list[str]]:
        with self._lock:
            return self.search_version, list(self.candidate_ids)

    def reset(self) -> None:
        with self._lock:
            self.preferences = {"min_budget": None, "max_budget": None, "max_walk_minutes": None,
                                "diet_tags": [], "prefer_indoor": False}
            self.candidate_ids = []
            self.search_version += 1


def validate_preferences(updates: dict[str, Any]) -> dict[str, Any]:
    """Validate only supplied fields, preserving explicit zero/false values."""
    unknown = set(updates) - set(PREFERENCE_FIELDS)
    if unknown:
        raise ValueError(f"Unknown preference field(s): {', '.join(sorted(unknown))}")
    result = dict(updates)
    for key in ("min_budget", "max_budget", "max_walk_minutes"):
        if key in result and result[key] is not None:
            value = result[key]
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{key} must be a non-negative integer or None")
    if "diet_tags" in result:
        tags = result["diet_tags"]
        if not isinstance(tags, (list, tuple)) or any(not isinstance(x, str) for x in tags):
            raise ValueError("diet_tags must be a list of strings")
        result["diet_tags"] = list(dict.fromkeys(x.strip().lower() for x in tags if x.strip()))
    if "exclude_meal_keywords" in result:
        keywords = result["exclude_meal_keywords"]
        if not isinstance(keywords, list) or any(not isinstance(word, str) for word in keywords):
            raise ValueError("exclude_meal_keywords must be a list of strings")
        result["exclude_meal_keywords"] = list(dict.fromkeys(
            word.strip().casefold() for word in keywords if word.strip()
        ))
    if "prefer_indoor" in result and not isinstance(result["prefer_indoor"], bool):
        raise ValueError("prefer_indoor must be a boolean")
    return result
