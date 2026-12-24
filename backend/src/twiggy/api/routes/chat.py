"""Genie over server-sent events: one event per tool call, then the reply."""

import asyncio
import json
import logging

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from ...agent.graph import chat
from ..deps import CurrentUser

router = APIRouter(prefix="/api")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    thread_id: str = Field(min_length=1, max_length=64)


@router.post("/chat")
async def chat_stream(body: ChatRequest, request: Request, user: CurrentUser):
    token = request.headers["authorization"].split(" ", 1)[1].strip()
    queue: asyncio.Queue = asyncio.Queue()

    async def run():
        async def on_step(step):
            result = step["result"]
            error = result.get("error") if isinstance(result, dict) else None
            await queue.put({"type": "tool", "name": step["tool"], "args": step["args"],
                             "error": error, "result": None if error else result})

        try:
            state = await chat(token, body.thread_id, body.message, on_step)
            await queue.put({"type": "reply", "text": state["reply"]})
        except Exception as error:
            logging.exception("chat failed")
            busy = "RateLimitError" in repr(error)
            text = "Genie is at its request limit. Try again shortly." if busy else "Something went wrong."
            await queue.put({"type": "reply", "text": text})
        await queue.put(None)

    async def events():
        task = asyncio.create_task(run())
        while (event := await queue.get()) is not None:
            yield f"data: {json.dumps(event)}\n\n"
        await task

    return StreamingResponse(events(), media_type="text/event-stream")
