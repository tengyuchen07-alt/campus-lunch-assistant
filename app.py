"""Campus lunch assistant entry point: CLI by default, DevUI with --devui."""

from __future__ import annotations

import argparse
import asyncio
import os
import sys

from dotenv import load_dotenv

from agent import create_framework_session

REQUIRED_ENV = (
    "AZURE_OPENAI_ENDPOINT",
    "AZURE_OPENAI_API_KEY",
    "AZURE_OPENAI_CHAT_DEPLOYMENT_NAME",
)


def build_assistant():
    """Create the lunch assistant session from environment settings."""
    load_dotenv(override=True)
    missing = [name for name in REQUIRED_ENV if not os.getenv(name)]
    if missing:
        raise SystemExit(
            "缺少環境變數：" + ", ".join(missing)
            + "。請複製 .env.example 為 .env 並填入 Azure 設定。"
        )

    from agent_framework.openai import OpenAIChatClient

    chat_client = OpenAIChatClient(
        base_url=os.getenv("AZURE_OPENAI_ENDPOINT"),
        api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        model=os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT_NAME"),
    )
    return create_framework_session(chat_client)


async def run_cli() -> None:
    assistant = build_assistant()
    print("校園午餐決策助理（輸入 exit 或 quit 離開）")
    while True:
        try:
            message = input("你：").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not message:
            continue
        if message.lower() in {"exit", "quit"}:
            break
        try:
            response = await assistant.run(message)
        except Exception as exc:
            print(f"助理：這一輪失敗了（{exc}），請再試一次。")
            continue
        print(f"助理：{getattr(response, 'text', None) or response}")


def run_devui() -> None:
    from agent_framework.devui import serve

    assistant = build_assistant()
    serve(
        entities=[assistant.agent],
        host="127.0.0.1",
        port=8080,
        auto_open=True,
        auth_enabled=False,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校園午餐決策助理")
    parser.add_argument("--devui", action="store_true", help="以 DevUI 網頁介面啟動")
    args = parser.parse_args(argv)

    if args.devui:
        run_devui()
    else:
        asyncio.run(run_cli())
    return 0


if __name__ == "__main__":
    sys.exit(main())