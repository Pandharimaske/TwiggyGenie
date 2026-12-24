from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse

from .api.routes import auth, chat, commerce
from .mcp_server.server import RequireToken, mcp
from .services.guardrails import Rejected

mcp_app = mcp.streamable_http_app()  # serves /mcp


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="Twiggy Commerce API", lifespan=lifespan)
app.add_middleware(RequireToken)
app.include_router(auth.router)
app.include_router(commerce.router)
app.include_router(chat.router)


@app.get("/", include_in_schema=False)
def web():
    return FileResponse(Path(__file__).parent / "web" / "index.html")


@app.exception_handler(Rejected)
def rejected(request: Request, exc: Rejected):
    return JSONResponse({"detail": str(exc)}, status_code=409)


@app.get("/health")
def health():
    return {"status": "ok"}


app.mount("/", mcp_app)  # keep last: it catches every remaining path
