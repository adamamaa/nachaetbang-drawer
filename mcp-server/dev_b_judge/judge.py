from datetime import date, timedelta
import re
from typing import Any

WEEKDAY_KO = ["월", "화", "수", "목", "금", "토", "일"]
URL_RE = re.compile(r"https?://\S+")

# In-memory cache keyed by file SHA-256 hash for deterministic replay
RESULT_CACHE: dict[str, dict[str, Any]] = {}

AMBIGUOUS_TOKENS = [
    "아니면",
    "또는",
    "월말",
    "월초",
    "중순",
    "초순",
    "하순",
    "내년",
    "다음주",
    "다음 주",
    "이번주",
    "이번 주",
    "다음달",
    "다음 달",
    "조만간",
    "쯤",
]


def _parse_deterministic_date(
    date_expr: str | None, base_dt: date, saved_dt: date | None = None
) -> tuple[date | None, str | None]:
    """확정 날짜 파싱 및 확인 필요 사유 반환.
    - 요일이 함께 표기된 경우 실제 달력 요일과 대조해 불일치 탐지
    - 애매한 표현('월말', '12/24 아니면 25', '내년 3월' 등)은 확인 필요로 분리
    - 연도 없는 M/D가 저장일(saved_dt)보다 60일 초과 앞서면 다음 해 일정으로 보정 (예: 12월에 적은 '1/10')
    """
    if not date_expr:
        return None, None
    expr = date_expr.strip()

    # Check multiple candidate dates (e.g., "12/24 아니면 25", "12/24 또는 25")
    if "아니면" in expr or "또는" in expr or re.search(r"\d{1,2}/\d{1,2}\s*[,~]\s*\d{1,2}/\d{1,2}", expr):
        return None, f"후보 날짜 여러 개 ({expr})"

    # Explicit YYYY/M/D or YYYY-M-D or YYYY.M.D (+ optional weekday)
    m_full = re.search(
        r"(\d{4})[./-](\d{1,2})[./-](\d{1,2})(?:\s*\(?([월화수목금토일])\)?)?", expr
    )
    if m_full:
        year, month, day = int(m_full.group(1)), int(m_full.group(2)), int(m_full.group(3))
        wd = m_full.group(4)
        try:
            dt = date(year, month, day)
        except ValueError:
            return None, f"유효하지 않은 날짜 ({expr})"
        if wd:
            actual_wd = WEEKDAY_KO[dt.weekday()]
            if actual_wd != wd:
                return None, f"날짜와 요일 불일치 ({year}/{month}/{day}은 {actual_wd}요일, 표기: {wd})"
        return dt, None

    # Check ambiguous expressions before M/D matching
    for tok in AMBIGUOUS_TOKENS:
        if tok in expr:
            return None, f"날짜 표현이 애매함 ({expr})"

    # M/D or M월 D일 (+ optional weekday check)
    m_md = re.search(
        r"(\d{1,2})\s*(?:/|월\s*)(\d{1,2})일?(?:\s*\(?([월화수목금토일])\)?)?", expr
    )
    if m_md:
        month, day, wd = int(m_md.group(1)), int(m_md.group(2)), m_md.group(3)
        ref_dt = saved_dt or base_dt
        year = ref_dt.year
        try:
            dt = date(year, month, day)
        except ValueError:
            if month == 2 and day == 29:
                try:
                    dt = date(year + 1, 2, 29)
                    year += 1
                except ValueError:
                    return None, f"유효하지 않은 날짜 ({expr})"
            else:
                return None, f"유효하지 않은 날짜 ({expr})"
        if (ref_dt - dt).days > 60:
            try:
                dt = date(year + 1, month, day)
            except ValueError:
                return None, f"유효하지 않은 날짜 ({expr})"
        if wd:
            actual_wd = WEEKDAY_KO[dt.weekday()]
            if actual_wd != wd:
                return None, f"날짜와 요일 불일치 ({dt.year}/{month}/{day}은 {actual_wd}요일, 표기: {wd})"
        return dt, None

    return None, f"날짜 해석 불가 ({expr})"


def judge_items(
    base_date: str,
    extracted_items: list[dict[str, Any]],
    file_hash: str = "",
) -> dict[str, Any]:
    """AI가 추출한 항목 목록(id, saved_on, text, place_name, place_id, date_expr, urls)을 받아
    코드 규칙으로 3분류(장소·일정·기타), 날짜 확정, 확인 필요, 잊은 것 점검표를 결정론적으로 계산합니다.
    """
    ids_sig = ",".join(str(item.get("id", idx)) for idx, item in enumerate(extracted_items))
    cache_key = f"{file_hash}:{base_date}:{len(extracted_items)}:{ids_sig}" if file_hash else ""
    if cache_key and cache_key in RESULT_CACHE:
        return RESULT_CACHE[cache_key]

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
        place_id = (item.get("place_id") or "").strip() or None
        date_expr = (item.get("date_expr") or "").strip() or None
        urls = item.get("urls") or URL_RE.findall(text)

        # 1) Link-only line check
        stripped_no_url = URL_RE.sub("", text).strip()
        if urls and not stripped_no_url and not place_name and not date_expr:
            needs_check.append(
                {"id": item_id, "text": text, "reason": "링크만 있는 줄 (내용 확인 필요)"}
            )
            others.append({"id": item_id, "saved_on": saved_on, "text": text, "urls": urls})
            continue

        # 2) Deterministic date resolution & weekday verification
        saved_dt = date.fromisoformat(saved_on)
        resolved_dt, check_reason = _parse_deterministic_date(
            date_expr, base_dt, saved_dt=saved_dt
        )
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
            # Merge duplicates by Kakao place_id first, fallback to normalized place_name
            norm_name = re.sub(r"\s+", "", place_name).lower()
            dedup_key = f"id:{place_id}" if place_id else f"name:{norm_name}"
            saved_dt = date.fromisoformat(saved_on)
            days_old = (base_dt - saved_dt).days
            if dedup_key in seen_places:
                existing = seen_places[dedup_key]
                existing["duplicate_count"] += 1
                # Keep earliest saved_on to accurately reflect how long it was forgotten
                if saved_on < existing["saved_on"]:
                    existing["saved_on"] = saved_on
                    existing["days_old"] = days_old
                    existing["forgotten_3weeks"] = days_old >= 21
            else:
                entry = {
                    "id": item_id,
                    "saved_on": saved_on,
                    "place_id": place_id,
                    "place_name": place_name,
                    "text": text,
                    "days_old": days_old,
                    "forgotten_3weeks": days_old >= 21,
                    "duplicate_count": 1,
                }
                seen_places[dedup_key] = entry
                places.append(entry)
        else:
            others.append({"id": item_id, "saved_on": saved_on, "text": text, "urls": urls})

    schedules.sort(key=lambda x: (x["d_day"], x["id"] or 0))
    past_schedules = [s for s in schedules if s["d_day"] < 0]
    urgent_7days = [s for s in schedules if 0 <= s["d_day"] <= 7]
    upcoming_schedules = [s for s in schedules if s["d_day"] > 7]
    forgotten_places = sorted(
        [p for p in places if p["forgotten_3weeks"]],
        key=lambda x: (x["saved_on"], x["id"] or 0),
    )

    # Next Saturday after base_date for deterministic "다시 보기" schedule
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

    if cache_key:
        RESULT_CACHE[cache_key] = result
    return result
