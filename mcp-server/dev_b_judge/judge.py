from datetime import date, timedelta
import re
from typing import Any

WEEKDAY_KO = ["월", "화", "수", "목", "금", "토", "일"]
URL_RE = re.compile(r"https?://\S+")

# In-memory cache keyed by file SHA-256 hash for deterministic replay
RESULT_CACHE: dict[str, dict[str, Any]] = {}


def _parse_deterministic_date(
    date_expr: str | None, base_dt: date
) -> tuple[date | None, str | None]:
    """확정 날짜 파싱 및 확인 필요 사유 반환."""
    if not date_expr:
        return None, None
    expr = date_expr.strip()

    if any(tok in expr for tok in ["아니면", "월말", "중순", "초순", "내년", "다음주", "이번주"]):
        if "아니면" in expr:
            return None, f"후보 날짜 여러 개 ({expr})"
        return None, f"날짜 표현이 애매함 ({expr})"

    m_full = re.search(r"(\d{4})[./-](\d{1,2})[./-](\d{1,2})", expr)
    if m_full:
        try:
            dt = date(int(m_full.group(1)), int(m_full.group(2)), int(m_full.group(3)))
            return dt, None
        except ValueError:
            return None, f"유효하지 않은 날짜 ({expr})"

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
