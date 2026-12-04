from contextlib import AsyncExitStack, asynccontextmanager
from datetime import date, datetime, timedelta
import hashlib
import os
import re
from typing import Any
from urllib.parse import quote

from fastapi import FastAPI, Header, HTTPException, Request
from fastmcp import FastMCP
import httpx

mcp = FastMCP("nachaetbang-drawer", stateless_http=True, json_response=True)

API_KEY = os.environ.get("MCP_API_KEY", "")
KAKAO_REST_API_KEY = os.environ.get("KAKAO_REST_API_KEY", "")
TREG_TOKEN = os.environ.get("TREG_TOKEN", "")

# In-memory cache keyed by file SHA-256 hash for deterministic replay
RESULT_CACHE: dict[str, dict[str, Any]] = {}
CHANNEL_ITEMS: list[dict[str, Any]] = []

WEEKDAY_KO = ["월", "화", "수", "목", "금", "토", "일"]
LINE_PATTERNS = [
    # KakaoTalk PC/Android export: [나] [오전 11:20] 내용
    re.compile(r"^\[(?P<sender>[^\]]+)\]\s+\[(?P<time>[^\]]+)\]\s+(?P<text>.+)$"),
    # KakaoTalk mobile/iOS export: 2026. 12. 14. 오후 2:10, 나 : 내용
    re.compile(
        r"^(?P<year>\d{4})\.\s*(?P<month>\d{1,2})\.\s*(?P<day>\d{1,2})\.\s+(?P<time>[^,]+),\s*(?P<sender>[^:]+)\s*:\s*(?P<text>.+)$"
    ),
]
DATE_DIVIDER_RE = re.compile(r"(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일")
SAVED_DATE_RE = re.compile(r"저장한 날짜\s*:\s*(\d{4})-(\d{2})-(\d{2})")
URL_RE = re.compile(r"https?://\S+")


def _load_sample_text() -> str:
    sample_path = os.path.join(os.path.dirname(__file__), "..", "sample_nachaetbang.txt")
    if os.path.exists(sample_path):
        with open(sample_path, "r", encoding="utf-8") as f:
            return f.read()
    local_sample = os.path.join(os.path.dirname(__file__), "sample_nachaetbang.txt")
    if os.path.exists(local_sample):
        with open(local_sample, "r", encoding="utf-8") as f:
            return f.read()
    return ""


@mcp.tool()
def parse_export(raw_text: str = "", use_sample: bool = False) -> dict[str, Any]:
    """카카오톡 나와의 채팅 내보내기 텍스트(.txt)를 파싱해 저장 기준일과 메시지 목록을 반환합니다.
    사용자가 '샘플로 해보기'를 요청하면 use_sample=True로 호출하세요.
    """
    text = _load_sample_text() if use_sample or not raw_text.strip() else raw_text
    if not text.strip():
        return {"error": "입력 텍스트가 비어 있습니다."}

    file_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    saved_match = SAVED_DATE_RE.search(text)
    saved_date = (
        f"{saved_match.group(1)}-{saved_match.group(2)}-{saved_match.group(3)}"
        if saved_match
        else date.today().isoformat()
    )

    current_date = saved_date
    items: list[dict[str, Any]] = []
    idx = 0

    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        div = DATE_DIVIDER_RE.search(line)
        if div and line.startswith("-"):
            current_date = f"{int(div.group(1)):04d}-{int(div.group(2)):02d}-{int(div.group(3)):02d}"
            continue

        matched = False
        for pat in LINE_PATTERNS:
            m = pat.match(line)
            if m:
                gd = m.groupdict()
                if "year" in gd and gd["year"]:
                    current_date = f"{int(gd['year']):04d}-{int(gd['month']):02d}-{int(gd['day']):02d}"
                msg_text = gd["text"].strip()
                urls = URL_RE.findall(msg_text)
                idx += 1
                items.append(
                    {
                        "id": idx,
                        "saved_on": current_date,
                        "text": msg_text,
                        "urls": urls,
                    }
                )
                matched = True
                break
        if not matched and not line.startswith("나와의 채팅") and not line.startswith("저장한 날짜"):
            # Fallback for plain pasted lines
            urls = URL_RE.findall(line)
            idx += 1
            items.append(
                {
                    "id": idx,
                    "saved_on": current_date,
                    "text": line,
                    "urls": urls,
                }
            )

    return {
        "file_hash": file_hash,
        "base_date": saved_date,
        "total_count": len(items),
        "items": items,
    }


def _parse_deterministic_date(
    date_expr: str | None, base_dt: date
) -> tuple[date | None, str | None]:
    """확정 날짜 파싱 및 확인 필요 사유 반환."""
    if not date_expr:
        return None, None
    expr = date_expr.strip()

    # Ambiguous expressions
    if any(tok in expr for tok in ["아니면", "월말", "중순", "초순", "내년", "다음주", "이번주"]):
        if "아니면" in expr:
            return None, f"후보 날짜 여러 개 ({expr})"
        return None, f"날짜 표현이 애매함 ({expr})"

    # Explicit YYYY/M/D or YYYY-M-D
    m_full = re.search(r"(\d{4})[./-](\d{1,2})[./-](\d{1,2})", expr)
    if m_full:
        try:
            dt = date(int(m_full.group(1)), int(m_full.group(2)), int(m_full.group(3)))
            return dt, None
        except ValueError:
            return None, f"유효하지 않은 날짜 ({expr})"

    # M/D or M월 D일 (+ optional weekday check)
    m_md = re.search(r"(\d{1,2})\s*(?:/|월\s*)(\d{1,2})일?(?:\s*\(?([월화수목금토일])\)?)?", expr)
    if m_md:
        month, day, wd = int(m_md.group(1)), int(m_md.group(2)), m_md.group(3)
        try:
            dt = date(base_dt.year, month, day)
        except ValueError:
            return None, f"유효하지 않은 날짜 ({expr})"
        if wd:
            actual_wd = WEEKDAY_KO[dt.weekday()]
            if actual_wd != wd:
                return None, f"날짜와 요일 불일치 ({month}/{day}은 {actual_wd}요일, 표기: {wd})"
        return dt, None

    return None, f"날짜 해석 불가 ({expr})"


@mcp.tool()
def judge_items(
    base_date: str,
    extracted_items: list[dict[str, Any]],
    file_hash: str = "",
) -> dict[str, Any]:
    """AI가 추출한 항목 목록(id, saved_on, text, place_name, date_expr, urls)을 받아
    코드 규칙으로 3분류(장소·일정·기타), 날짜 확정, 확인 필요, 잊은 것 점검표를 결정론적으로 계산합니다.
    """
    if file_hash and file_hash in RESULT_CACHE:
        return RESULT_CACHE[file_hash]

    base_dt = date.fromisoformat(base_date)
    places: list[dict[str, Any]] = []
    schedules: list[dict[str, Any]] = []
    others: list[dict[str, Any]] = []
    needs_check: list[dict[str, Any]] = []

    seen_places: dict[str, dict[str, Any]] = {}

    for item in extracted_items:
        item_id = item.get("id")
        saved_on = item.get("saved_on") or base_date
        text = (item.get("text") or "").strip()
        place_name = (item.get("place_name") or "").strip() or None
        date_expr = (item.get("date_expr") or "").strip() or None
        urls = item.get("urls") or URL_RE.findall(text)

        # Link-only line check
        stripped_no_url = URL_RE.sub("", text).strip()
        if urls and not stripped_no_url and not place_name and not date_expr:
            needs_check.append(
                {"id": item_id, "text": text, "reason": "링크만 있는 줄 (내용 확인 필요)"}
            )
            others.append({"id": item_id, "saved_on": saved_on, "text": text, "urls": urls})
            continue

        resolved_dt, check_reason = _parse_deterministic_date(date_expr, base_dt)
        if check_reason:
            needs_check.append({"id": item_id, "text": text, "reason": check_reason})

        if resolved_dt is not None:
            d_day = (resolved_dt - base_dt).days
            status = (
                "이미 지남"
                if d_day < 0
                else ("7일 이내 마감" if d_day <= 7 else "다가오는 일정")
            )
            schedules.append(
                {
                    "id": item_id,
                    "saved_on": saved_on,
                    "text": text,
                    "date": resolved_dt.isoformat(),
                    "d_day": d_day,
                    "status": status,
                }
            )
        elif place_name:
            norm_key = re.sub(r"\s+", "", place_name).lower()
            saved_dt = date.fromisoformat(saved_on)
            days_old = (base_dt - saved_dt).days
            if norm_key in seen_places:
                seen_places[norm_key]["duplicate_count"] += 1
            else:
                entry = {
                    "id": item_id,
                    "saved_on": saved_on,
                    "place_name": place_name,
                    "text": text,
                    "days_old": days_old,
                    "forgotten_3weeks": days_old >= 21,
                    "duplicate_count": 1,
                }
                seen_places[norm_key] = entry
                places.append(entry)
        else:
            others.append({"id": item_id, "saved_on": saved_on, "text": text, "urls": urls})

    schedules.sort(key=lambda x: x["d_day"])
    past_schedules = [s for s in schedules if s["d_day"] < 0]
    urgent_7days = [s for s in schedules if 0 <= s["d_day"] <= 7]
    upcoming_schedules = [s for s in schedules if s["d_day"] > 7]
    forgotten_places = sorted(
        [p for p in places if p["forgotten_3weeks"]], key=lambda x: x["saved_on"]
    )

    # Next Saturday after base_date for "다시 보기" schedule
    days_until_sat = (5 - base_dt.weekday()) % 7
    if days_until_sat == 0:
        days_until_sat = 7
    revisit_sat = (base_dt + timedelta(days=days_until_sat)).isoformat()

    result = {
        "base_date": base_date,
        "summary": {
            "total": len(extracted_items),
            "places_count": len(places),
            "schedules_count": len(schedules),
            "others_count": len(others),
            "past_count": len(past_schedules),
            "urgent_7days_count": len(urgent_7days),
            "forgotten_places_count": len(forgotten_places),
            "needs_check_count": len(needs_check),
        },
        "urgent_7days": urgent_7days,
        "upcoming_schedules": upcoming_schedules,
        "past_schedules": past_schedules,
        "forgotten_places": forgotten_places[:3],
        "revisit_saturday": revisit_sat,
        "places": places,
        "needs_check": needs_check,
        "others": others,
    }

    if file_hash:
        RESULT_CACHE[file_hash] = result
    return result


@mcp.tool()
async def find_place(place_name: str) -> dict[str, Any]:
    """카카오 로컬 API로 장소를 검색해 고정된 장소 ID, 주소, 카테고리, 전화번호, 카카오맵 링크를 반환합니다."""
    if not KAKAO_REST_API_KEY:
        query = quote(place_name)
        return {
            "place_name": place_name,
            "kakao_map_url": f"https://map.kakao.com/link/search/{query}",
            "note": "KAKAO_REST_API_KEY 미설정으로 검색 링크를 반환했습니다.",
        }

    url = "https://dapi.kakao.com/v2/local/search/keyword.json"
    headers = {"Authorization": f"KakaoAK {KAKAO_REST_API_KEY}"}
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(url, headers=headers, params={"query": place_name, "size": 1})
        resp.raise_for_status()
        docs = resp.json().get("documents", [])
        if not docs:
            return {"place_name": place_name, "found": False}
        doc = docs[0]
        return {
            "found": True,
            "place_id": doc.get("id"),
            "place_name": doc.get("place_name"),
            "category": doc.get("category_name"),
            "address": doc.get("road_address_name") or doc.get("address_name"),
            "phone": doc.get("phone"),
            "kakao_map_url": doc.get("place_url"),
        }


@mcp.tool()
async def read_link(url: str) -> dict[str, Any]:
    """Treg API로 인스타 게시물 캡션이나 블로그/웹 본문을 불러옵니다. 실패 시 안전 안내 문구를 반환합니다."""
    if not TREG_TOKEN:
        return {
            "url": url,
            "status": "fallback",
            "message": "링크는 보관했어요, 캡션을 붙여 주세요",
        }
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                "https://treg.to/call/crawl4ai.scrape",
                headers={"X-Treg-Token": TREG_TOKEN},
                json={"url": url},
            )
            if resp.status_code == 200:
                data = resp.json()
                return {"url": url, "status": "ok", "content": str(data)[:1500]}
    except Exception:
        pass
    return {
        "url": url,
        "status": "fallback",
        "message": "링크는 보관했어요, 캡션을 붙여 주세요",
    }


@mcp.tool()
def make_calendar(events: list[dict[str, str]]) -> dict[str, Any]:
    """일정 목록(title, date: YYYY-MM-DD, start_time: HH:MM 선택, description 선택)을 받아
    전날 오전 9시 알림(VALARM)이 포함된 iCalendar(.ics) 텍스트와 구글 캘린더 추가 링크를 생성합니다.
    """
    ics_lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Nachaetbang Drawer//KR",
        "CALSCALE:GREGORIAN",
    ]
    google_links = []

    for idx, ev in enumerate(events, start=1):
        title = ev.get("title", "나챗방 일정")
        dt_str = ev["date"]
        start_time = ev.get("start_time", "10:00")
        desc = ev.get("description", "나챗방 서랍 비서에서 생성된 일정")

        dt_obj = datetime.strptime(f"{dt_str} {start_time}", "%Y-%m-%d %H:%M")
        end_obj = dt_obj + timedelta(hours=1)
        alarm_obj = datetime.strptime(dt_str, "%Y-%m-%d") - timedelta(days=1)
        alarm_dt = alarm_obj.replace(hour=9, minute=0)

        dtstart = dt_obj.strftime("%Y%m%dT%H%M00")
        dtend = end_obj.strftime("%Y%m%dT%H%M00")
        trigger = alarm_dt.strftime("%Y%m%dT%H%M00")

        uid = hashlib.sha256(f"{title}-{dtstart}".encode("utf-8")).hexdigest()[:12]
        ics_lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{uid}@nachaetbang",
                f"SUMMARY:{title}",
                f"DESCRIPTION:{desc}",
                f"DTSTART;TZID=Asia/Seoul:{dtstart}",
                f"DTEND;TZID=Asia/Seoul:{dtend}",
                "BEGIN:VALARM",
                "ACTION:DISPLAY",
                f"DESCRIPTION:{title} 하루 전 알림",
                f"TRIGGER;VALUE=DATE-TIME:{trigger}Z",
                "END:VALARM",
                "END:VEVENT",
            ]
        )

        g_url = (
            "https://calendar.google.com/calendar/render?action=TEMPLATE"
            f"&text={quote(title)}&dates={dtstart}/{dtend}&details={quote(desc)}"
        )
        google_links.append({"title": title, "date": dt_str, "google_calendar_url": g_url})

    ics_lines.append("END:VCALENDAR")
    return {
        "count": len(events),
        "google_calendar_links": google_links,
        "ics_content": "\r\n".join(ics_lines),
    }


@mcp.tool()
def load_channel_items() -> dict[str, Any]:
    """전용 1:1 카톡 채널(/kakao-webhook)로 모아 둔 링크·메모 목록을 반환합니다."""
    return {
        "base_date": date.today().isoformat(),
        "total_count": len(CHANNEL_ITEMS),
        "items": CHANNEL_ITEMS,
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with AsyncExitStack() as stack:
        await stack.enter_async_context(mcp.session_manager.run())
        yield


app = FastAPI(title="나챗방 서랍 MCP 서버", lifespan=lifespan)


@app.get("/health")
async def health():
    return {"status": "ok", "cached_files": len(RESULT_CACHE), "channel_items": len(CHANNEL_ITEMS)}


@app.post("/kakao-webhook")
async def kakao_webhook(request: Request):
    """카카오 i 오픈빌더 스킬 서버 웹훅 (5초 타임아웃 대응: 1초 내 DB 저장 후 즉시 응답)."""
    body = await request.json()
    utterance = body.get("userRequest", {}).get("utterance", "").strip()
    if utterance:
        CHANNEL_ITEMS.append(
            {
                "id": len(CHANNEL_ITEMS) + 1,
                "saved_on": date.today().isoformat(),
                "text": utterance,
                "urls": URL_RE.findall(utterance),
            }
        )
    return {
        "version": "2.0",
        "template": {
            "outputs": [
                {
                    "simpleText": {
                        "text": f"✅ 나챗방 서랍에 보관했어요! (현재 {len(CHANNEL_ITEMS)}건)\n에이전트에서 '채널에 모아 둔 거 정리해줘'라고 말씀하시면 한 번에 정리해 드립니다."
                    }
                }
            ]
        },
    }


@app.middleware("http")
async def verify_api_key(request: Request, call_next):
    if API_KEY and request.url.path.startswith("/mcp"):
        req_key = request.headers.get("x-api-key", "")
        if req_key != API_KEY:
            raise HTTPException(status_code=401, detail="Invalid x-api-key")
    return await call_next(request)


app.mount("/", mcp.streamable_http_app())
