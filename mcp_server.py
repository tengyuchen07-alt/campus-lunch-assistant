import random
from fastmcp import FastMCP

mcp = FastMCP("Campus Lunch Picker")


# 核心抽選邏輯
def choose_lunch(candidate_ids: list[str], rng=None) -> dict:

    if len(candidate_ids) == 0:
        return {
            "status": "empty",
            "picked_id": None
        }

    # 如果沒有指定隨機來源，就使用 random
    if rng is None:
        rng = random

    picked_id = rng.choice(candidate_ids)

    return {
        "status": "success",
        "picked_id": picked_id
    }


# 提供 MCP 工具
@mcp.tool
def pick_lunch(candidate_ids: list[str]) -> dict:
    """從目前的候選餐廳 ID 中隨機抽選一家。"""

    return choose_lunch(candidate_ids)


if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="127.0.0.1",
        port=8000
    )
