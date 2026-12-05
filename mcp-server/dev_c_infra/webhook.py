from datetime import date
import re
from typing import Any

from fastapi import APIRouter, Request

URL_RE = re.compile(r"https?://\S+")
CHANNEL_ITEMS: list[dict[str, Any]] = []

router = APIRouter()


def load_channel_items() -> dict[str, Any]:
    """전용 1:1 카톡 채널(/kakao-webhook)로 모아 둔 링크·메모 목록을 반환합니다."""
    return {
        "base_date": date.today().isoformat(),
        "total_count": len(CHANNEL_ITEMS),
        "items": CHANNEL_ITEMS,
    }


@router.post("/kakao-webhook")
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
