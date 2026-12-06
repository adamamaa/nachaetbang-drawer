import os

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastmcp import FastMCP

from dev_a_parser import parse_export, read_link
from dev_b_judge import RESULT_CACHE, find_place, judge_items, make_calendar
from dev_c_infra import CHANNEL_ITEMS, load_channel_items, router as webhook_router

mcp = FastMCP("nachaetbang-drawer")
API_KEY = os.environ.get("MCP_API_KEY", "")

# Register MCP tools from each developer's dedicated module
mcp.tool()(parse_export)
mcp.tool()(read_link)
mcp.tool()(judge_items)
mcp.tool()(find_place)
mcp.tool()(make_calendar)
mcp.tool()(load_channel_items)

# FastMCP 4.x Streamable HTTP ASGI app (stateless mode for cloud stability)
mcp_app = mcp.http_app(path="/mcp", stateless_http=True)

app = FastAPI(title="나챗방 서랍 MCP 서버", lifespan=mcp_app.lifespan)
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
            return JSONResponse(status_code=401, content={"detail": "Invalid x-api-key"})
    return await call_next(request)


app.mount("/", mcp_app)
