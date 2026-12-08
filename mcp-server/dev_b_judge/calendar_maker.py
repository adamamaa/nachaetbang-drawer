from datetime import datetime, timedelta
import hashlib
import re
from typing import Any
from urllib.parse import quote


def _escape_ics_text(value: str) -> str:
    """RFC 5545 TEXT 이스케이프: 줄바꿈·백슬래시·세미콜론·쉼표를 변환해 여러 줄 제목에서도 .ics 파싱 오류를 방지합니다."""
    normalized = value.replace("\r\n", "\n").replace("\r", "\n")
    return (
        normalized.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def _parse_event_date(raw: str | None) -> datetime | None:
    """'2026-12-18', '2026.12.18', '2026/12/18', '2026년 12월 18일' 형식을 안전하게 파싱합니다."""
    if not raw or not isinstance(raw, str):
        return None
    s = raw.strip()
    try:
        return datetime.strptime(s, "%Y-%m-%d")
    except ValueError:
        pass
    m = re.search(r"(\d{4})\s*(?:[./-]|년\s*)(\d{1,2})\s*(?:[./-]|월\s*)(\d{1,2})", s)
    if m:
        try:
            return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


def _parse_event_time(raw: str | None) -> tuple[int, int]:
    """'10:00', '9:30', '오전 10시', '오후 7시 30분', '19시' 등을 (hour, minute)으로 변환하고 실패 시 (10, 0)을 반환합니다."""
    if not raw or not isinstance(raw, str):
        return 10, 0
    s = raw.strip()
    m_hm = re.fullmatch(r"(\d{1,2}):(\d{2})(?::\d{2})?", s)
    if m_hm:
        h, mi = int(m_hm.group(1)), int(m_hm.group(2))
        if 0 <= h <= 23 and 0 <= mi <= 59:
            return h, mi
    m_ko = re.search(r"(오전|오후|AM|PM|am|pm)?\s*(\d{1,2})\s*시(?:\s*(\d{1,2})\s*분?)?", s)
    if m_ko:
        ampm = (m_ko.group(1) or "").lower()
        h = int(m_ko.group(2))
        mi = int(m_ko.group(3) or 0)
        if ampm in ("오후", "pm") and 1 <= h < 12:
            h += 12
        elif ampm in ("오전", "am") and h == 12:
            h = 0
        if 0 <= h <= 23 and 0 <= mi <= 59:
            return h, mi
    return 10, 0


def make_calendar(events: list[dict[str, str]]) -> dict[str, Any]:
    """일정 목록(title, date: YYYY-MM-DD, start_time: HH:MM 선택, description 선택)을 받아
    전날 오전 9시(KST) 알림(VALARM)이 포함된 RFC 5545 iCalendar(.ics) 텍스트와
    구글 캘린더 추가 링크(Asia/Seoul)를 생성합니다.
    """
    ics_lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Nachaetbang Drawer//KR",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-TIMEZONE:Asia/Seoul",
    ]
    google_links = []

    for ev in events:
        title = (ev.get("title") or "나챗방 일정").strip()
        base_day = _parse_event_date(ev.get("date"))
        if base_day is None:
            continue
        dt_str = base_day.strftime("%Y-%m-%d")
        hour, minute = _parse_event_time(ev.get("start_time"))
        desc = (ev.get("description") or "나챗방 서랍 비서에서 생성된 일정").strip()
        g_title = " ".join(line.strip() for line in title.splitlines() if line.strip()) or "나챗방 일정"

        dt_obj = base_day.replace(hour=hour, minute=minute)
        end_obj = dt_obj + timedelta(hours=1)

        # Previous day 09:00 KST -> UTC (00:00Z) for exact cross-client alarm
        alarm_kst = (base_day - timedelta(days=1)).replace(hour=9, minute=0)
        trigger_utc = (alarm_kst - timedelta(hours=9)).strftime("%Y%m%dT%H%M00Z")

        # Deterministic DTSTAMP based on event date so .ics is byte-identical across runs
        dtstamp_utc = (dt_obj - timedelta(hours=9)).strftime("%Y%m%dT%H%M00Z")
        dtstart_utc = dtstamp_utc
        dtend_utc = (end_obj - timedelta(hours=9)).strftime("%Y%m%dT%H%M00Z")
        dtstart_local = dt_obj.strftime("%Y%m%dT%H%M00")
        dtend_local = end_obj.strftime("%Y%m%dT%H%M00")

        uid = hashlib.sha256(f"{title}-{dtstart_local}".encode("utf-8")).hexdigest()[:12]
        ics_title = _escape_ics_text(title)
        ics_desc = _escape_ics_text(desc)
        ics_alarm_desc = _escape_ics_text(f"{g_title} 하루 전 오전 9시 알림")
        ics_lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{uid}@nachaetbang",
                f"DTSTAMP:{dtstamp_utc}",
                f"SUMMARY:{ics_title}",
                f"DESCRIPTION:{ics_desc}",
                f"DTSTART:{dtstart_utc}",
                f"DTEND:{dtend_utc}",
                "BEGIN:VALARM",
                "ACTION:DISPLAY",
                f"DESCRIPTION:{ics_alarm_desc}",
                f"TRIGGER;VALUE=DATE-TIME:{trigger_utc}",
                "END:VALARM",
                "END:VEVENT",
            ]
        )

        g_url = (
            "https://calendar.google.com/calendar/render?action=TEMPLATE"
            f"&text={quote(g_title)}"
            f"&dates={dtstart_local}/{dtend_local}"
            "&ctz=Asia/Seoul"
            f"&details={quote(desc)}"
        )
        google_links.append({"title": g_title, "date": dt_str, "google_calendar_url": g_url})

    ics_lines.append("END:VCALENDAR")
    return {
        "count": len(google_links),
        "google_calendar_links": google_links,
        "ics_content": "\r\n".join(ics_lines),
    }
