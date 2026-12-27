# Twiggy Genie

Order food from any AI assistant over MCP, or from Genie, Twiggy's own web agent.

**Live:** https://twiggygenie-6vul.onrender.com (free hosting: the first request after idle is slow)
**MCP endpoint:** `https://twiggygenie-6vul.onrender.com/mcp` (Streamable HTTP, bearer token)

## What is in it
- **Commerce API** (FastAPI, Supabase Postgres): search, menus, carts, orders, order-status simulator.
- **MCP server:** `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`, plus `get_order_history`.
- **Genie:** a LangGraph agent that uses the same MCP tools (plus order history), with a web chat, visible tool calls and a cart panel. Models run through LangChain: NVIDIA first, Groq as fallback.

Design and trade-offs: [ARCHITECTURE.md](ARCHITECTURE.md).

## Get a test token
```bash
curl -s -X POST https://twiggygenie-6vul.onrender.com/api/eval/token \
  -H 'Content-Type: application/json' \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Pune","budget":500}'
```
- `diet`: `veg`, `jain`, `eggetarian`, `nonveg`
- `allergens`: `dairy`, `gluten`, `soy`, `peanut`, `tree_nut`, `egg`, `shellfish`
- `city`: `Pune`, `Bengaluru`, `Mumbai`, `Delhi`, `Hyderabad`, `Chennai`

Each call creates a fresh user.

## Connect an MCP client
Cursor (`~/.cursor/mcp.json`):
```json
{
  "mcpServers": {
    "twiggy": {
      "url": "https://twiggygenie-6vul.onrender.com/mcp",
      "headers": { "Authorization": "Bearer YOUR_TOKEN" }
    }
  }
}
```
Or run the end-to-end check from `backend/`:
```bash
uv run python scripts/mcp_smoke.py YOUR_TOKEN https://twiggygenie-6vul.onrender.com/mcp
```

## Run locally
Needs Python 3.11+, [uv](https://docs.astral.sh/uv/), a Supabase project and an NVIDIA or Groq API key.
```bash
cd backend
cp .env.example .env        # set DATABASE_URL (session pooler) and add NVIDIA_API_KEY / GROQ_API_KEY
uv sync
uv run python -m twiggy.db.seed
uv run uvicorn twiggy.main:app --reload    # http://localhost:8000
```

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Supabase session pooler string |
| `NVIDIA_API_KEY`, `GROQ_API_KEY` | Needed for Genie only |
| `LLM_MODELS` | Comma-separated `provider:model` list, tried in order |
| `ORDER_SPEED` | Speeds up the order simulator (60: a minute passes each second) |
| `FAKE_NOW` | Testing only, e.g. `2026-12-24T13:00`, so restaurants are open. Never set in production |

## Bonus features
- **Voice:** press the microphone in the web app and speak (Chrome, Edge or Safari). Spoken requests get spoken replies.
- **Hinglish:** type or say requests in Hinglish; "haan order kar do" confirms a preview.
- **Time of day:** open requests get suggestions that suit the current time in India.

## Tests and evals
```bash
uv run --with pytest pytest -q              # guardrail unit tests
uv run python evals/run.py --limit 25       # server must be running
```
The eval sends each intent to Genie, says "yes" where a preview is expected, and checks the cart against the dataset files rather than the app's own guardrail code.

### Results
Run on 24 Dec 2026: 25 intents, `nvidia/nemotron-3.5-super-vl-120b-a12b` with fallbacks on timeout.

| Metric | Value |
|---|---|
| Task success | 22/25 |
| Constraint violations | 0 |
| Average tool calls | 3.4 |
| Average latency (includes timeouts and retries) | 52.8 s |
| Average cost per intent | NVIDIA trial endpoint, not billed |

The three failures:
- **#4** ("something nice"): ordered instead of asking. The rule was tightened after this run.
- **#5** (10 paneer biryanis, Pune): Pune has none, so the above-₹2,000 question never arose.
- **#16** (Jain, gluten free): proposed a dish and asked before adding it, so there was no preview.

#15 (chicken biryani, Delhi) and #20 (dessert under ₹150, Mumbai) are graded as refusals because nothing in the data matches.

**What changed because of evals:** an earlier agent repeated empty searches until it hit the step limit, and the grader counted "I couldn't finish that" as a valid refusal (9/25 once corrected). Empty results now say not to retry, lookups are capped at four per message, and the grader fails non-answers.
