import asyncio
from fastmcp import Client

MCP_URL = "http://127.0.0.1:8000/mcp"


async def pick_lunch(candidate_ids: list[str]) -> dict:

    try:
        async with Client(MCP_URL) as client:

            result = await client.call_tool(
                "pick_lunch",
                {"candidate_ids": candidate_ids}
            )

            return result.data

    except Exception:
        return {
            "status": "error",
            "picked_id": None,
            "message": "抽選服務暫時無法使用"
        }


async def main():

    candidate_ids = ["R001", "R002", "R003"]

    print("目前候選餐廳：", candidate_ids)

    result = await pick_lunch(candidate_ids)

    print("抽選結果：", result)


if __name__ == "__main__":
    asyncio.run(main())
