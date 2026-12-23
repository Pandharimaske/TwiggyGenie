"""Chat with Genie in the terminal: uv run python scripts/chat.py <token>"""

import asyncio
import json
import sys
import uuid

from dotenv import load_dotenv

load_dotenv()

from twiggy.agent.graph import chat  # noqa: E402


async def main(token: str):
    thread = uuid.uuid4().hex
    while text := input("\nyou> ").strip():
        state = await chat(token, thread, text)
        for step in state["trace"]:
            failed = step["result"].get("error", "") if isinstance(step["result"], dict) else ""
            print(f"  [{step['tool']}] {json.dumps(step['args'])} {failed}")
        print("genie>", state["reply"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    asyncio.run(main(sys.argv[1]))
