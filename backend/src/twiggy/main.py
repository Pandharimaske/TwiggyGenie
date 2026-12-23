from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .api.routes import auth, commerce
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


@app.exception_handler(Rejected)
def rejected(request: Request, exc: Rejected):
    return JSONResponse({"detail": str(exc)}, status_code=409)


@app.get("/health")
def health():
    return {"status": "ok"}


app.mount("/", mcp_app)  # keep last: it catches every remaining path
