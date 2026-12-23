"""End-to-end MCP check: uv run python scripts/mcp_smoke.py <token> [url]"""

import asyncio
import json
import sys

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main(token: str, url: str):
    headers = {"Authorization": f"Bearer {token}"}
    async with streamablehttp_client(url, headers=headers) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            print(len(tools), "tools:", ", ".join(t.name for t in tools))

            async def call(name, **args):
                result = await session.call_tool(name, args)
                data = result.structuredContent
                text = json.dumps(data) if data else result.content[0].text
                print(f"\n{name} -> {'ERROR ' if result.isError else ''}{text[:300]}")
                return data

            found = await call("search_restaurants", max_price=300)
            await call("place_order", confirmation_id="made-up")  # must fail
            await call("add_to_cart", dish_id=found["result"][0]["dishes"][0]["id"], replace_cart=True)
            preview = await call("preview_order")
            order = await call("place_order", confirmation_id=preview["confirmation_id"])
            await call("track_order", order_id=order["id"])
            await call("cancel_order", order_id=order["id"])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    asyncio.run(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8000/mcp"))
