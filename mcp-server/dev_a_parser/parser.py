from datetime import date
import hashlib
import os
import re
from typing import Any

URL_RE = re.compile(r"https?://\S+")
DATE_DIVIDER_RE = re.compile(r"(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일")
SAVED_DATE_RE = re.compile(r"저장한 날짜\s*:\s*(\d{4})-(\d{2})-(\d{2})")

LINE_PATTERNS = [
    # KakaoTalk PC/Android export: [나] [오전 11:20] 내용
    re.compile(r"^\[(?P<sender>[^\]]+)\]\s+\[(?P<time>[^\]]+)\]\s+(?P<text>.+)$"),
    # KakaoTalk mobile/iOS export: 2026. 12. 14. 오후 2:10, 나 : 내용
    re.compile(
        r"^(?P<year>\d{4})\.\s*(?P<month>\d{1,2})\.\s*(?P<day>\d{1,2})\.\s+(?P<time>[^,]+),\s*(?P<sender>[^:]+)\s*:\s*(?P<text>.+)$"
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
                idx += 1
                items.append(
                    {
                        "id": idx,
                        "saved_on": current_date,
                        "text": msg_text,
                        "urls": URL_RE.findall(msg_text),
                    }
                )
                matched = True
                break

        if not matched and not line.startswith("나와의 채팅") and not line.startswith("저장한 날짜"):
            idx += 1
            items.append(
                {
                    "id": idx,
                    "saved_on": current_date,
                    "text": line,
                    "urls": URL_RE.findall(line),
                }
            )

    return {
        "file_hash": file_hash,
        "base_date": saved_date,
        "total_count": len(items),
        "items": items,
    }
