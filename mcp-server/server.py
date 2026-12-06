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
    saved_on: str = Field(..., description="저장 날짜 YYYY-MM-DD")
    text: str = Field(..., description="메시지 원문")
    place_name: Optional[str] = Field(default=None, description="추출한 가게/장소 이름 (없으면 null)")
    place_id: Optional[str] = Field(default=None, description="카카오 장소 ID (없으면 null)")
    date_expr: Optional[str] = Field(default=None, description="원문 속 날짜 표현 그대로 (없으면 null)")
    urls: list[str] = Field(default_factory=list, description="메시지에 포함된 URL 목록")


class CalendarEvent(BaseModel):
    title: str = Field(..., description="일정 제목")
    date: str = Field(..., description="일정 날짜 YYYY-MM-DD")
    start_time: str = Field(default="10:00", description="시작 시각 HH:MM")
    description: str = Field(default="나챗방 서랍 비서에서 생성된 일정", description="일정 설명")


@mcp.tool()
def parse_export(raw_text: str = "", use_sample: bool = False) -> str:
    """카카오톡 나와의 채팅 내보내기 텍스트(.txt)를 파싱해 저장 기준일과 메시지 목록을 반환합니다.
    사용자가 '샘플로 해보기'를 요청하면 use_sample=True로 호출하세요.
    """
    result = _parse_export(raw_text=raw_text, use_sample=use_sample)
    return _compact(result)


@mcp.tool()
def judge_items(
    base_date: str,
    extracted_items: list[ExtractedItem],
    file_hash: str = "",
) -> str:
    """AI가 추출한 항목 목록을 받아 코드 규칙으로 3분류(장소·일정·기타), 날짜 확정, 확인 필요,
    잊은 것 점검표를 결정론적으로 계산합니다.
    """
    raw_items = [item.model_dump() for item in extracted_items]
    full = _judge_items(base_date=base_date, extracted_items=raw_items, file_hash=file_hash)
    # Trim unused full arrays (past_schedules, others) so response stays compact (<6,000 chars)
    trimmed = {k: v for k, v in full.items() if k not in ("past_schedules", "others")}
    return _compact(trimmed)


@mcp.tool()
async def find_place(place_name: str) -> str:
    """카카오 로컬 API로 장소를 검색해 고정된 장소 ID, 주소, 카테고리, 전화번호, 카카오맵 링크를 반환합니다."""
    return _compact(await _find_place(place_name=place_name))


def _clean_text_snippet(text: str, max_len: int = 1200) -> str:
    """Remove raw markdown link syntax and excessive whitespace so tool output never breaks markdown tables."""
    # Replace [label](url) with just label
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    # Remove leftover broken markdown link fragments like [Sign in](https://...
    cleaned = re.sub(r"\[[^\]]*\]\([^\s)]*", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:max_len]


@mcp.tool()
async def read_link(url: str) -> str:
    """링크 내용을 불러옵니다: 인스타·스레드·X 게시물 캡션과 블로그/웹 본문(Treg), 유튜브 영상 제목·채널명(oEmbed).
    네이버·카카오·구글 지도 링크는 지도 페이지를 열지 않고 지도 종류(구글은 장소명)만 알려 주므로,
    가게 이름은 같은 메시지 내용에서 찾아 find_place로 확인하세요."""
    res = await _read_link(url=url)
    if isinstance(res, dict) and res.get("status") == "ok" and isinstance(res.get("content"), str):
        res = {**res, "content": _clean_text_snippet(res["content"])}
    return _compact(res)


@mcp.tool()
def make_calendar(events: list[CalendarEvent]) -> str:
    """일정 목록을 받아 전날 오전 9시(KST) 알림(VALARM)이 포함된 .ics 텍스트와 구글 캘린더 추가 링크를 생성합니다."""
    raw_events = [ev.model_dump() for ev in events]
    return _compact(_make_calendar(events=raw_events))


@mcp.tool()
def load_channel_items() -> str:
    """전용 1:1 카톡 채널(/kakao-webhook)로 모아 둔 링크·메모 목록을 반환합니다."""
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
