import csv
from datetime import date, datetime, timedelta, timezone
import hashlib
from io import StringIO
import os
import re
from typing import Any

URL_RE = re.compile(r"https?://\S+")
DATE_FIELDS = r"(?P<year>\d{4})\s*[년.]\s*(?P<month>\d{1,2})\s*[월.]\s*(?P<day>\d{1,2})\s*[일.]"
ENGLISH_DATE_FIELDS = r"(?P<month>[a-z]{3,9})\s+(?P<day>\d{1,2}),\s*(?P<year>\d{4})"
ISO_DATE_FIELDS = r"(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})"
CLOCK = r"(?:(?:오전|오후|AM|PM)\s*)?\d{1,2}:\d{2}(?::\d{2})?(?:\s*(?:AM|PM))?"
WEEKDAY = r"[월화수목금토일]요일"
ENGLISH_WEEKDAY = r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s*"
MONTH_NUMBERS = {name: index for index, name in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
DATE_DIVIDERS = (
    re.compile(rf"-{{3,}}\s*{DATE_FIELDS}(?:\s*{WEEKDAY})?\s*-{{3,}}"),
    re.compile(rf"{DATE_FIELDS}\s*{WEEKDAY}"),
    re.compile(rf"{DATE_FIELDS}\s+{CLOCK}", re.IGNORECASE),
    re.compile(rf"{CLOCK},\s*{DATE_FIELDS}", re.IGNORECASE),
    re.compile(rf"-{{3,}}\s*{ENGLISH_WEEKDAY}{ENGLISH_DATE_FIELDS}\s*-{{3,}}", re.IGNORECASE),
    re.compile(rf"{ENGLISH_WEEKDAY}{ENGLISH_DATE_FIELDS}", re.IGNORECASE),
)
SAVED_DATE_PATTERNS = (
    re.compile(rf"저장한 날짜\s*:\s*{ISO_DATE_FIELDS}\b"),
    re.compile(rf"저장한 날짜\s*:\s*{DATE_FIELDS}"),
    re.compile(rf"Date Saved\s*:\s*{ENGLISH_DATE_FIELDS}\b", re.IGNORECASE),
)
EXPORT_TITLE_RE = re.compile(
    r"(?:나와의 채팅|.+\s+카카오톡 대화|KakaoTalk Chats with .+|Talk_\d[^\r\n]*\.txt)", re.IGNORECASE
)
MEDIA_PLACEHOLDER_RE = re.compile(
    r"(?:사진(?:\s*\d+\s*장)?|이모티콘|동영상(?:\s*\d+\s*개)?|음성\s*메시지|photo|\d+\s+photos|emoticon|video)",
    re.IGNORECASE,
)
KST = timezone(timedelta(hours=9))

LINE_PATTERNS = (
    # KakaoTalk PC export: [나] [오전 11:20] 내용
    re.compile(rf"\[[^\]]+\]\s*\[{CLOCK}\]\s*(?P<text>.*)", re.IGNORECASE),
    # KakaoTalk mobile export: 2026. 12. 14. 오후 2:10, 나 : 내용
    re.compile(
        rf"{DATE_FIELDS}\s+{CLOCK},\s*[^:]+\s*:\s*(?P<text>.*)", re.IGNORECASE
    ),
    re.compile(
        rf"{CLOCK},\s*{DATE_FIELDS},\s*[^:]+\s*:\s*(?P<text>.*)", re.IGNORECASE
    ),
    # Some iOS exports inherit the date from the preceding date divider.
    re.compile(rf"{CLOCK},\s*[^:]+\s*:\s*(?P<text>.*)", re.IGNORECASE),
    re.compile(rf"{ENGLISH_DATE_FIELDS}\s+at\s+{CLOCK},\s*[^:]+\s*:\s*(?P<text>.*)", re.IGNORECASE),
)


def _load_sample_text() -> str:
    base_dir = os.path.dirname(os.path.dirname(__file__))
    candidates = [
        os.path.join(base_dir, "sample_nachaetbang.txt"),
        os.path.join(base_dir, "..", "sample_nachaetbang.txt"),
    ]
    for path in candidates:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
    return ""


def _matched_date(match: re.Match[str]) -> str | None:
    month = match["month"]
    try:
        month_number = int(month) if month.isdecimal() else MONTH_NUMBERS[month[:3].lower()]
        return date(int(match["year"]), month_number, int(match["day"])).isoformat()
    except (KeyError, ValueError):
        return None


def _saved_date_from_header(text: str) -> str | None:
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or EXPORT_TITLE_RE.fullmatch(line):
            continue
        for pattern in SAVED_DATE_PATTERNS:
            if match := pattern.match(line):
                return _matched_date(match)
        break
    return None


def _append_item(items: list[dict[str, Any]], saved_on: str, text: str) -> None:
    text = "\n".join(
        line for line in text.splitlines() if not MEDIA_PLACEHOLDER_RE.fullmatch(line.strip())
    ).strip()
    if text:
        items.append(
            {
                "id": len(items) + 1,
                "saved_on": saved_on,
                "text": text,
                "urls": URL_RE.findall(text),
            }
        )


def _parse_mac_csv(text: str) -> list[dict[str, Any]] | None:
    first_line = text.partition("\n")[0]
    if len(first_line) > 128 or "," not in first_line:
        return None
    header = [field.strip().casefold() for field in next(csv.reader([first_line]))]
    if header != ["date", "user", "message"]:
        return None

    rows = csv.reader(StringIO(text, newline=""))
    next(rows)
    items: list[dict[str, Any]] = []
    for row in rows:
        if len(row) != len(header) or not row[1].strip():
            continue
        try:
            timestamp = datetime.fromisoformat(row[0].strip())
        except ValueError:
            continue
        if timestamp.tzinfo is not None:
            timestamp = timestamp.astimezone(KST)
        _append_item(items, timestamp.date().isoformat(), row[2])
    return items


def parse_export(raw_text: str = "", use_sample: bool = False) -> dict[str, Any]:
    """카카오톡 나와의 채팅 내보내기(.txt 또는 Mac .csv)를 파싱해 기준일과 메시지 목록을 반환합니다.
    사용자가 '샘플로 해보기'를 요청하면 use_sample=True로 호출하세요.
    """
    text = _load_sample_text() if use_sample or not raw_text.strip() else raw_text
    if not text.strip():
        return {"error": "입력 텍스트가 비어 있습니다."}

    file_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    export_text = text.removeprefix("\ufeff")
    saved_date = _saved_date_from_header(export_text) or datetime.now(KST).date().isoformat()
    items = _parse_mac_csv(export_text)
    if items is None:
        items = _parse_text_messages(export_text, saved_date)
    return {
        "file_hash": file_hash,
        "base_date": saved_date,
        "total_count": len(items),
        "items": items,
    }


def _parse_text_messages(export_text: str, saved_date: str) -> list[dict[str, Any]]:
    current_date = saved_date
    items: list[dict[str, Any]] = []
    message_lines: list[str] | None = None

    for raw_line in export_text.splitlines():
        line = raw_line.strip()
        divider = next((match for pattern in DATE_DIVIDERS if (match := pattern.fullmatch(line))), None)
        if divider and (divider_date := _matched_date(divider)):
            if message_lines is not None:
                _append_item(items, current_date, "\n".join(message_lines))
                message_lines = None
            current_date = divider_date
            continue

        for pattern in LINE_PATTERNS:
            match = pattern.fullmatch(line)
            if match:
                inline_date = current_date
                if "year" in match.groupdict():
                    inline_date = _matched_date(match)
                    if inline_date is None:
                        continue
                if message_lines is not None:
                    _append_item(items, current_date, "\n".join(message_lines))
                current_date = inline_date
                message_lines = [match["text"]]
                break
        else:
            if message_lines is not None:
                message_lines.append(raw_line.rstrip())
            elif not items and (
                EXPORT_TITLE_RE.fullmatch(line) or any(pattern.match(line) for pattern in SAVED_DATE_PATTERNS)
            ):
                continue
            else:
                _append_item(items, current_date, line)

    if message_lines is not None:
        _append_item(items, current_date, "\n".join(message_lines))

    return items
