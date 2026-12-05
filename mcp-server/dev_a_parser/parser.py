from datetime import date
import hashlib
import os
import re
from typing import Any

URL_RE = re.compile(r"https?://\S+")
DATE_FIELDS = r"(?P<year>\d{4})\s*[년.]\s*(?P<month>\d{1,2})\s*[월.]\s*(?P<day>\d{1,2})\s*[일.]"
CLOCK = r"(?:(?:오전|오후|AM|PM)\s*)?\d{1,2}:\d{2}(?::\d{2})?(?:\s*(?:AM|PM))?"
DATE_DIVIDER_RE = re.compile(rf"-{{3,}}\s*{DATE_FIELDS}(?:\s*[월화수목금토일]요일)?\s*-{{3,}}")
SAVED_DATE_RE = re.compile(r"^저장한 날짜\s*:\s*(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})\b", re.MULTILINE)
EXPORT_TITLE_RE = re.compile(r"(?:나와의 채팅|.+\s+카카오톡 대화)")

LINE_PATTERNS = [
    # KakaoTalk PC/Android export: [나] [오전 11:20] 내용
    re.compile(rf"\[[^\]]+\]\s*\[{CLOCK}\]\s*(?P<text>.*)", re.IGNORECASE),
    # KakaoTalk mobile export: 2026. 12. 14. 오후 2:10, 나 : 내용
    re.compile(
        rf"{DATE_FIELDS}\s+{CLOCK},\s*[^:]+\s*:\s*(?P<text>.*)", re.IGNORECASE
    ),
]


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
    try:
        return date(*(int(match.group(field)) for field in ("year", "month", "day"))).isoformat()
    except ValueError:
        return None


def _append_item(items: list[dict[str, Any]], saved_on: str, text: str) -> None:
    text = text.strip()
    if text:
        items.append(
            {
                "id": len(items) + 1,
                "saved_on": saved_on,
                "text": text,
                "urls": URL_RE.findall(text),
            }
        )


def parse_export(raw_text: str = "", use_sample: bool = False) -> dict[str, Any]:
    """카카오톡 나와의 채팅 내보내기 텍스트(.txt)를 파싱해 저장 기준일과 메시지 목록을 반환합니다.
    사용자가 '샘플로 해보기'를 요청하면 use_sample=True로 호출하세요.
    """
    text = _load_sample_text() if use_sample or not raw_text.strip() else raw_text
    if not text.strip():
        return {"error": "입력 텍스트가 비어 있습니다."}

    file_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    export_text = text.removeprefix("\ufeff")
    saved_match = SAVED_DATE_RE.search(export_text)
    saved_date = (_matched_date(saved_match) if saved_match else None) or date.today().isoformat()

    current_date = saved_date
    items: list[dict[str, Any]] = []
    message_lines: list[str] | None = None

    for raw_line in export_text.splitlines():
        line = raw_line.strip()
        divider = DATE_DIVIDER_RE.fullmatch(line)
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
            elif not items and (EXPORT_TITLE_RE.fullmatch(line) or SAVED_DATE_RE.match(line)):
                continue
            else:
                _append_item(items, current_date, line)

    if message_lines is not None:
        _append_item(items, current_date, "\n".join(message_lines))

    return {
        "file_hash": file_hash,
        "base_date": saved_date,
        "total_count": len(items),
        "items": items,
    }
