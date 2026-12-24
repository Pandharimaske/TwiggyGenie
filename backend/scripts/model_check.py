"""Which models can drive Genie? uv run python scripts/model_check.py"""

import asyncio
import time

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

load_dotenv()

CANDIDATES = [
    "qwen/qwen4-35b-a3b",
    "z-ai/glm-5.3-flash",
    "nvidia/nemotron-3.5-lightning-30b-a3b",
    "nvidia/nemotron-3.5-super-vl-120b-a12b",
    "moonshotai/kimi-k3.1-pro",
]
TOOL = {"type": "function", "function": {
    "name": "search_restaurants", "description": "Search dishes",
    "parameters": {"type": "object", "properties": {
        "max_price": {"type": "integer"},
        "exclude_allergens": {"type": "array", "items": {"type": "string"}},
    }},
}}
ASK = "Find food under 300 rupees. I am allergic to peanuts."


async def main():
    for name in CANDIDATES:
        passed, times = 0, []
        for _ in range(3):
            start = time.perf_counter()
            try:
                model = init_chat_model(f"nvidia:{name}", temperature=0).bind_tools([TOOL])
                calls = (await asyncio.wait_for(model.ainvoke(ASK), 60)).tool_calls
                args = calls[0]["args"] if calls else {}
                passed += args.get("max_price") == 300 and "peanut" in str(args.get("exclude_allergens"))
            except Exception as error:
                print(f"  {name}: {str(error)[:120] or type(error).__name__}")
                break
            times.append(time.perf_counter() - start)
        average = sum(times) / len(times) if times else 0
        print(f"{name}: {passed}/3 correct tool calls, {average:.1f}s average")


asyncio.run(main())
