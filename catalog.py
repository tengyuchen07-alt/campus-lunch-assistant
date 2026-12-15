"""Load and validate the team's restaurant CSV."""
import csv
from dataclasses import dataclass
from pathlib import Path

FIELDS = (
    "restaurant_id", "name", "meal_name", "price_twd",
    "walk_minutes", "diet_tags", "indoor_seating",
)
DIET_TAGS = frozenset({"vegetarian", "vegan"})


@dataclass(frozen=True)
class Restaurant:
    restaurant_id: str
    name: str
    meal_name: str
    price_twd: int
    walk_minutes: int
    diet_tags: tuple[str, ...]
    indoor_seating: bool


def _integer(value: str, field: str, minimum: int) -> int:
    if not value.isascii() or not value.isdecimal() or int(value) < minimum:
        raise ValueError(f"{field} 必須是大於等於 {minimum} 的整數")
    return int(value)


def load_catalog(path: str | Path) -> list[Restaurant]:
    """Read UTF-8 or UTF-8 with BOM and report invalid rows with line numbers."""
    records = []
    seen_ids = set()
    with Path(path).open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, strict=True)
        try:
            if tuple(next(reader, ())) != FIELDS:
                raise ValueError("第 1 行：CSV 欄位名稱或順序不符合規格")
            for row in reader:
                if not row or (len(row) == 1 and not row[0].strip()):
                    continue
                try:
                    if len(row) != len(FIELDS):
                        raise ValueError(f"需要 {len(FIELDS)} 欄，實際有 {len(row)} 欄")
                    record_id, name, meal, price, walk, tags, seating = (
                        value.strip() for value in row
                    )
                    if not record_id:
                        raise ValueError("restaurant_id 缺漏")
                    if record_id in seen_ids:
                        raise ValueError(f"restaurant_id 重複：{record_id}")
                    for field, value in (("name", name), ("meal_name", meal)):
                        if not value or not value.strip("?？"):
                            raise ValueError(f"{field} 缺漏或已變成問號，請從原始試算表重新匯出")
                    diet_tags = tuple(tag.strip().lower() for tag in tags.split("|")) if tags else ()
                    unknown = set(diet_tags) - DIET_TAGS
                    if unknown:
                        raise ValueError(f"diet_tags 包含無效標籤：{sorted(unknown)}")
                    seating = seating.lower()
                    if seating not in {"true", "false"}:
                        raise ValueError("indoor_seating 必須是 TRUE 或 FALSE")
                    records.append(Restaurant(
                        record_id, name, meal, _integer(price, "price_twd", 1),
                        _integer(walk, "walk_minutes", 0), diet_tags, seating == "true",
                    ))
                    seen_ids.add(record_id)
                except ValueError as error:
                    raise ValueError(f"第 {reader.line_num} 行：{error}") from error
        except csv.Error as error:
            raise ValueError(f"第 {reader.line_num} 行：CSV 語法錯誤：{error}") from error
    return records
