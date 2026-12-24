"""Structured extraction of the rules a message sets, so code can enforce them.
The agent still reads the full conversation and decides what to do."""

import json
import re

from pydantic import BaseModel, ValidationError

from ..core.constants import ALLERGEN_ALIASES, ALLERGENS
from .llm import complete, text_of


class Understanding(BaseModel):
    new_request: bool = False  # starts a new order, so earlier limits no longer apply
    actionable: bool = False  # enough detail to search without asking anything
    max_total: int | None = None
    max_eta_minutes: int | None = None
    allergens: list[str] = []


PROMPT = f"""Extract rules from a food ordering message (English or Hinglish). Do not invent any.
- new_request: true when the message asks for food afresh ("something nice" counts). false for changes to a
  cart, "make it two", confirmations, order status and cancellations.
- actionable: true if it names a dish, cuisine, restaurant, meal, diet, price, taste, delivery time or "my usual".
  "something nice" or a bare greeting is false.
- max_total: a rupee limit such as "under 300". max_eta_minutes: a delivery time limit.
- allergens: only ones the user says they must avoid.
Reply with JSON only, matching: {json.dumps(Understanding.model_json_schema())}"""

NEGATION = re.compile(r"allerg|\bno\b|without|free|avoid|can.?t (eat|have)|nahi|mat ", re.I)


def scan_allergens(text: str) -> set[str]:
    """Safety net beside the model. Over-blocking is acceptable; missing an allergy is not."""
    words = " ".join(c for c in re.split(r"[,.;]|\bbut\b", text.lower()) if NEGATION.search(c))
    return {w for w in [*ALLERGENS, *ALLERGEN_ALIASES] if re.search(rf"\b{w.replace('_', '.')}s?\b", words)}


async def understand(text: str, last_reply: str) -> tuple[Understanding, object]:
    messages = [
        {"role": "system", "content": PROMPT},
        {"role": "user", "content": f"Assistant said: {last_reply or '-'}\nMessage: {text}"},
    ]
    # prompt-based JSON works with every model; schema modes differ between providers
    response = await complete(messages)
    content = text_of(response)
    try:
        found = Understanding.model_validate_json(content[content.find("{") : content.rfind("}") + 1])
    except ValidationError:
        found = Understanding()
    return found, response.usage_metadata
