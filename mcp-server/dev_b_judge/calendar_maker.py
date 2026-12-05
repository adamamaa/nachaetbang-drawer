from datetime import datetime, timedelta
import hashlib
from typing import Any
from urllib.parse import quote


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

    for ev in events:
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
        # Convert KST(UTC+9) 09:00 to UTC 00:00 for RFC 5545 absolute TRIGGER
        trigger_utc = (alarm_dt - timedelta(hours=9)).strftime("%Y%m%dT%H%M00Z")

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
                f"TRIGGER;VALUE=DATE-TIME:{trigger_utc}",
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
