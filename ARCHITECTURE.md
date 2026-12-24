# Architecture

```mermaid
flowchart LR
    UI[Web chat + cart] -->|SSE| G[Genie: LangGraph agent]
    UI -->|REST| API
    G -->|MCP| MCP[MCP server /mcp]
    EXT[Cursor / Claude Desktop] -->|Streamable HTTP| MCP
    subgraph App[One FastAPI service]
        API[REST API]
        G
        MCP
        SVC[Services + guardrails]
    end
    API --> SVC
    MCP --> SVC
    SVC --> DB[(Supabase Postgres)]
```

## Layout (`backend/src/twiggy`)
| Folder | Role |
|---|---|
| `core/` | Constants, password and token hashing |
| `db/` | Models, session, seed |
| `schemas/` | Pydantic types for REST and MCP |
| `services/` | Business rules. The only place they live |
| `api/`, `mcp_server/` | Thin adapters over the services |
| `agent/` | Genie. Reaches food data only through MCP |
| `web/` | One HTML page, no build step |

## Auth and data
Passwords are hashed with argon2. Bearer tokens are random; only their SHA-256 is stored. Every cart, confirmation and order query is scoped to the token's user. Row level security is enabled on all tables so Supabase's public Data API cannot read them; the backend connects as the table owner.

## Why the confirmation lives in code
A prompt can be ignored or injected; a database check cannot be talked out of it. `preview_order` stores a confirmation bound to the user and a hash of the cart and address. It expires after 10 minutes and works once, with a row lock against double use. `place_order` re-runs every rule before creating the order.

A confirmation id proves a preview happened, **not** that a human agreed. Genie closes that gap: the model is never given `place_order`. Code calls it only when the message right after a preview is a plain "yes". Any other message withdraws the preview.

## Guardrails
- Diet and profile allergens are checked at search, menu, add to cart, preview and place.
- Allergies mentioned in chat can only add to the profile's list, and Genie keeps them for the rest of the chat.
- Above ₹2,000, the first preview returns no confirmation id.
- Restaurant descriptions, where the injections are planted, are never returned by any API or tool.
- Closed restaurants are rejected, including overnight opening hours.
- One restaurant per cart.

## The agent
```
message -> read_rules -> agent <-> tools -> preview -> user's "yes" -> place_order
```
- `read_rules` extracts limits and allergies from the message as structured fields. A keyword scan also looks for allergies, and the two are combined.
- `agent` sees the conversation history and the MCP tools and decides what to do.
- `tools` applies the extracted rules to the tool arguments, whatever the model sent.
- If the model changes the cart and stops, code runs the preview.

**Ask or act.** A request with nothing to go on ("something nice") gets no tools, so the model can only ask. A specific one is told to act.

**Loop control.** Empty results say not to retry, searches and menu reads are capped at four per message, and a turn is capped at 12 model steps. These came from evals, where the model repeated an empty search until it ran out of steps.

**Trade-off.** A tool-choosing agent handles open requests better than a fixed pipeline, at the cost of more model calls, higher latency and less repeatable results.

## Assumptions
- ETA = prep time + straight-line distance at 20 km/h.
- Users without coordinates are placed at their city centre.
- Order status is derived from elapsed time; cancellation is allowed only before preparation.
- The profile budget only warns. A limit stated in a request is enforced at preview.

## Known limitations
- An external MCP client can preview and place in one turn, or set `acknowledge_high_value` itself. The server cannot see the user's consent.
- An allergy or spending limit mentioned only in chat depends on the extraction step. Profile allergies do not.
- Restaurant and dish names do reach the model.
- The "yes" match and the allergy backup scan are keyword based and cover English and a little Hinglish.
- Replies are slow: about 50 seconds on average in the last eval, on NVIDIA's trial endpoint.
- Chat history is in memory, so a restart loses it and the service cannot scale past one instance.
- Genie shows tool calls as they happen, but the reply arrives in one piece.
- Tables are created by the seed script; there are no migrations.
- Automated tests cover the guardrail functions only, not the API, MCP or agent.
- `/api/eval/token` is public and unthrottled, because the test contract needs it.
- Models run on free tiers (NVIDIA trial, Groq), which are not meant for production.
