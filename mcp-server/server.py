from contextlib import AsyncExitStack, asynccontextmanager
import os

from fastapi import FastAPI, HTTPException, Request
from fastmcp import FastMCP

from dev_a_parser import parse_export, read_link
from dev_b_judge import RESULT_CACHE, find_place, judge_items, make_calendar
from dev_c_infra import CHANNEL_ITEMS, load_channel_items, router as webhook_router

mcp = FastMCP("nachaetbang-drawer", stateless_http=True, json_response=True)
API_KEY = os.environ.get("MCP_API_KEY", "")

# Register MCP tools from each developer's dedicated module
mcp.tool()(parse_export)
mcp.tool()(read_link)
mcp.tool()(judge_items)
mcp.tool()(find_place)
mcp.tool()(make_calendar)
mcp.tool()(load_channel_items)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with AsyncExitStack() as stack:
        await stack.enter_async_context(mcp.session_manager.run())
        yield


app = FastAPI(title="나챗방 서랍 MCP 서버", lifespan=lifespan)
app.include_router(webhook_router)


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "cached_files": len(RESULT_CACHE),
        "channel_items": len(CHANNEL_ITEMS),
    }


@app.middleware("http")
async def verify_api_key(request: Request, call_next):
    if API_KEY and request.url.path.startswith("/mcp"):
        req_key = request.headers.get("x-api-key", "")
        if req_key != API_KEY:
            raise HTTPException(status_code=401, detail="Invalid x-api-key")
    return await call_next(request)


app.mount("/", mcp.streamable_http_app())
