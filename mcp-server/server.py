import json
import os
import re
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastmcp import FastMCP
from pydantic import BaseModel, Field

from dev_a_parser import parse_export as _parse_export, read_link as _read_link
from dev_b_judge import (
    RESULT_CACHE,
    find_place as _find_place,
    judge_items as _judge_items,
    make_calendar as _make_calendar,
)
from dev_c_infra import (
    CHANNEL_ITEMS,
    load_channel_items as _load_channel_items,
    router as webhook_router,
)

mcp = FastMCP("nachaetbang-drawer")
API_KEY = os.environ.get("MCP_API_KEY", "")


def _compact(data: object) -> str:
    """Serialize compactly (no indentation) to stay well under Be My Agent's 6,000-char tool output limit."""
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


class ExtractedItem(BaseModel):
    id: int = Field(..., description="메시지 고유 번호")
    saved_on: str = Field(..., description="저장 날짜 (YYYY-MM-DD)")
    text: str = Field(..., description="메시지 원문 텍스트")
    place_name: Optional[str] = Field(default=None, description="장소 또는 매장 이름")
    place_id: Optional[str] = Field(default=None, description="카카오 장소 식별자")
    date_expr: Optional[str] = Field(default=None, description="원문 날짜 표현")
    urls: list[str] = Field(default_factory=list, description="포함된 URL 목록")


class CalendarEvent(BaseModel):
    title: str = Field(..., description="일정 제목")
    date: str = Field(..., description="일정 날짜 (YYYY-MM-DD)")
    start_time: str = Field(default="10:00", description="시작 시각 (HH:MM)")
    description: str = Field(default="나챗방 서랍 비서 일정", description="일정 상세 설명")


@mcp.tool(
    title="카카오톡 대화 내보내기 파싱",
    description="카카오톡 대화 내보내기 텍스트(.txt 또는 CSV)를 파싱해 저장 기준일, 파일 해시, 메시지 목록을 반환합니다. use_sample이 true이면 내장 샘플 데이터를 반환합니다.",
    annotations={
        "title": "카카오톡 대화 내보내기 파싱",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
def parse_export(raw_text: str = "", use_sample: bool = False) -> str:
    result = _parse_export(raw_text=raw_text, use_sample=use_sample)
    return _compact(result)


@mcp.tool(
    title="메시지 분류 및 일정·장소 판정",
    description="항목 목록을 규칙 기반으로 3분류(장소·일정·기타)하고 확정 날짜, 요일 일치 여부, 확인 필요 사유, 요약 집계를 계산해 반환합니다.",
    annotations={
        "title": "메시지 분류 및 일정·장소 판정",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
def judge_items(
    base_date: str,
    extracted_items: list[ExtractedItem],
    file_hash: str = "",
) -> str:
    raw_items = [item.model_dump() for item in extracted_items]
    full = _judge_items(base_date=base_date, extracted_items=raw_items, file_hash=file_hash)
    # Trim unused full arrays (past_schedules, others) so response stays compact (<6,000 chars)
    trimmed = {k: v for k, v in full.items() if k not in ("past_schedules", "others")}
    return _compact(trimmed)


@mcp.tool(
    title="카카오맵 장소 검색",
    description="카카오 로컬 API로 장소명을 검색해 장소 ID, 주소, 카테고리, 전화번호, 카카오맵 URL을 반환합니다.",
    annotations={
        "title": "카카오맵 장소 검색",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def find_place(place_name: str) -> str:
    return _compact(await _find_place(place_name=place_name))


def _clean_text_snippet(text: str, max_len: int = 1200) -> str:
    """Remove raw markdown link syntax and excessive whitespace so tool output never breaks markdown tables."""
    # Replace [label](url) with just label
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    # Remove leftover broken markdown link fragments like [Sign in](https://...
    cleaned = re.sub(r"\[[^\]]*\]\([^\s)]*", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:max_len]


@mcp.tool(
    title="공개 링크 메타데이터 및 본문 조회",
    description="공개 URL(인스타그램·스레드·X·블로그·유튜브·지도 링크)의 게시물 본문 텍스트, 영상 제목 또는 지도 서비스 종류를 조회해 반환합니다.",
    annotations={
        "title": "공개 링크 메타데이터 및 본문 조회",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def read_link(url: str) -> str:
    res = await _read_link(url=url)
    if isinstance(res, dict) and res.get("status") == "ok" and isinstance(res.get("content"), str):
        res = {**res, "content": _clean_text_snippet(res["content"])}
    return _compact(res)


@mcp.tool(
    title="캘린더 일정 및 알림 생성",
    description="확정 일정 목록으로 전날 오전 9시(KST) 알림(VALARM)이 포함된 iCalendar(.ics) 문자열과 구글 캘린더 등록 URL을 생성해 반환합니다.",
    annotations={
        "title": "캘린더 일정 및 알림 생성",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
def make_calendar(events: list[CalendarEvent]) -> str:
    raw_events = [ev.model_dump() for ev in events]
    return _compact(_make_calendar(events=raw_events))


@mcp.tool(
    title="채널 보관 메모 목록 조회",
    description="서버 메모리에 보관된 채널 수신 메모 목록을 조회해 반환합니다.",
    annotations={
        "title": "채널 보관 메모 목록 조회",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
def load_channel_items() -> str:
    return _compact(_load_channel_items())


# FastMCP 4.x Streamable HTTP ASGI app (stateless mode for cloud stability)
mcp_app = mcp.http_app(path="/mcp", stateless_http=True)

app = FastAPI(title="나챗방 서랍 MCP 서버", lifespan=mcp_app.lifespan)
app.include_router(webhook_router)


@app.api_route("/health", methods=["GET", "HEAD"])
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
