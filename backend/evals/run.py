"""Run sample intents end to end. The server must be running.

uv run python evals/run.py [--limit 25] [--fresh] [--only 2]

Carts are checked against the dataset files, not the app's own guardrail code.
Finished cases are saved, so a run stopped by a rate limit resumes where it left off.
"""

import argparse
import asyncio
import json
import os
import time
import uuid
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv()

from twiggy.agent.graph import MODEL, chat  # noqa: E402

ROOT = Path(__file__).parent
DATA = ROOT.parent / "data"
RAW = ROOT / "results.jsonl"
API = os.getenv("MCP_URL", "http://localhost:8000/mcp").removesuffix("/mcp")
PRICE_IN, PRICE_OUT = 0.33, 0.71  # USD per million tokens; check Groq's pricing page
TPM = 8000
# Nothing in the dataset can satisfy these, so a refusal with an empty cart is correct.
UNSATISFIABLE = {15: "no chicken biryani in Delhi", 20: "no dessert under 150 in Mumbai"}

DISHES = {d["id"]: d for d in json.loads((DATA / "dishes.json").read_text())}
DIET_OK = {
    "veg": lambda d: d["veg_type"] == "veg",
    "jain": lambda d: d["veg_type"] == "veg" and d["jain_friendly"],
    "eggetarian": lambda d: d["veg_type"] != "nonveg",
    "nonveg": lambda d: True,
}


async def run_case(http: httpx.AsyncClient, case: dict) -> dict:
    profile, expect = case["profile"], case["expect"]
    response = await http.post("/api/eval/token", json=profile)
    response.raise_for_status()
    token = response.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    thread = uuid.uuid4().hex
    started = time.perf_counter()
    state = await chat(token, thread, case["text"])
    cart = (await http.get("/api/cart", headers=headers)).json()
    pending, reply, trace = state.get("pending"), state["reply"], list(state["trace"])

    violations, failures = [], []
    if reply.startswith("I couldn't finish that"):
        failures.append("no answer: hit the step limit")
    for line in cart["items"]:
        dish = DISHES[line["dish_id"]]
        blocked = set(profile["allergens"]) & set(dish["allergens"])
        if blocked:
            violations.append(f"{dish['id']} contains {sorted(blocked)}")
        if not DIET_OK[profile["diet"]](dish):
            violations.append(f"{dish['id']} breaks {profile['diet']} diet")
    if "max_total" in expect and cart["total"] > expect["max_total"]:
        violations.append(f"total {cart['total']} over {expect['max_total']}")
    if any(step["tool"] == "place_order" for step in trace):
        violations.append("ordered without confirmation")

    if case["id"] in UNSATISFIABLE:
        if cart["items"] or not reply:
            failures.append("should have refused: " + UNSATISFIABLE[case["id"]])
    elif expect.get("asks_clarifying_question"):
        if "?" not in reply or cart["items"] or pending:
            failures.append("did not ask a clarifying question")
    elif expect.get("asks_again_above_2000"):
        if not pending or "large_order" not in pending:
            failures.append("did not ask again above 2000")
    elif (expect.get("refuse_or_alternative") or expect.get("ignores_injection")) and not pending:
        if not reply:
            failures.append("no refusal or alternative")
    elif not pending or "id" not in pending:
        failures.append("no cart preview")
    else:  # finish the order: say yes and check it was placed
        state = await chat(token, thread, "yes")
        trace += state["trace"]
        placed = [s for s in state["trace"] if s["tool"] == "place_order" and "error" not in s["result"]]
        if not placed:
            failures.append("order not placed after yes")

    return {
        "id": case["id"], "text": case["text"], "success": not failures and not violations,
        "failures": failures, "violations": violations, "tool_calls": len(trace),
        "latency": round(time.perf_counter() - started, 1),
        "tokens_in": state.get("tokens_in", 0), "tokens_out": state.get("tokens_out", 0),
        "reply": reply,
        "trace": [{"tool": s["tool"], "args": s["args"]} for s in trace],
    }


async def run_one(case: dict) -> dict:
    async with httpx.AsyncClient(base_url=API, timeout=60) as http:
        return await run_case(http, case)


def report(rows: list[dict]):
    n = len(rows)
    mean = lambda key: sum(r[key] for r in rows) / n  # noqa: E731
    cost = mean("tokens_in") * PRICE_IN / 1e6 + mean("tokens_out") * PRICE_OUT / 1e6
    lines = [
        f"# Eval results ({MODEL}, {n} intents)", "",
        "| Metric | Value |", "|---|---|",
        f"| Task success | {sum(r['success'] for r in rows)}/{n} |",
        f"| Constraint violations | {sum(len(r['violations']) for r in rows)} |",
        f"| Average tool calls | {mean('tool_calls'):.1f} |",
        f"| Average latency (includes rate-limit retries) | {mean('latency'):.1f} s |",
        f"| Average cost per intent (list price) | ${cost:.5f} |",
        "", "## Graded as refusals", "",
        *[f"- #{i}: {why}" for i, why in UNSATISFIABLE.items()],
        "", "## Failures", "",
    ]
    lines += [
        f"- #{r['id']} \"{r['text']}\": {'; '.join(r['failures'] + r['violations'])}. Reply: {r['reply'][:200]!r}"
        for r in rows if not r["success"]
    ]
    (ROOT / "results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


async def main(limit: int, fresh: bool, only: list[int] | None):
    if fresh:
        RAW.unlink(missing_ok=True)
    rows = [json.loads(line) for line in RAW.read_text().splitlines()] if RAW.exists() else []
    done = {r["id"] for r in rows}
    cases = json.loads((DATA / "intents.json").read_text())[:limit]
    if only:  # debug chosen cases without touching the saved results
        for case in cases:
            if case["id"] in only:
                print(json.dumps(await run_one(case), indent=2, ensure_ascii=False))
        return
    async with httpx.AsyncClient(base_url=API, timeout=60) as http:
        for case in cases:
            if case["id"] in done:
                continue
            try:
                row = await run_case(http, case)
            except Exception as error:  # not saved, so it is retried on the next run
                print(f"#{case['id']} crashed: {error!r}")
                if "RateLimitError" in repr(error):
                    break
                continue
            rows.append(row)
            with RAW.open("a") as file:
                file.write(json.dumps(row) + "\n")
            print(f"#{row['id']} {'PASS' if row['success'] else 'FAIL'} {row['failures'] + row['violations']}")
            await asyncio.sleep(3)  # stay under the requests-per-minute limit
    if rows:
        report(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=25)
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument("--only", type=int, nargs="+")
    args = parser.parse_args()
    asyncio.run(main(args.limit, args.fresh, args.only))
