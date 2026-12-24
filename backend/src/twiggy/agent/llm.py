"""Any LangChain chat model, chosen by env. Later entries in LLM_MODELS are fallbacks.

LLM_MODELS="provider:model,provider:model". Each provider needs its langchain package and API key.
"""

import asyncio
import logging
import os

from langchain.chat_models import init_chat_model

DEFAULT = (
    "nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b,"
    "nvidia:nvidia/nemotron-3.5-lightning-30b-a3b,"
    "groq:openai/gpt-oss-120b"
)
MODELS = os.getenv("LLM_MODELS", DEFAULT).split(",")
MODEL = MODELS[0]


async def complete(messages: list, tools: list | None = None):
    """messages and tools use the OpenAI dict format, which LangChain accepts. Returns an AIMessage."""
    last: Exception | None = None
    for spec in MODELS:
        try:
            model = init_chat_model(spec.strip(), temperature=0)
            if tools:
                model = model.bind_tools(tools)
            return await asyncio.wait_for(model.ainvoke(messages), 30)
        except Exception as error:  # provider errors differ by package
            logging.warning("LLM %s failed: %r", spec, error)
            last = error
    raise last


def text_of(message) -> str:
    """Some providers return a list of content blocks."""
    content = message.content
    if isinstance(content, str):
        return content
    return "".join(b.get("text", "") for b in content if isinstance(b, dict))
