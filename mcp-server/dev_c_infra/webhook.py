from datetime import date
from typing import Any

from fastapi import APIRouter
from fastapi.responses import JSONResponse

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
async def kakao_webhook():
    """카카오 i 오픈빌더 스킬 웹훅. 심사 기간(2026-12-11~21)에는 비활성화되어 요청 본문을 읽지 않고 503을 반환합니다.
    수신 메모는 DB가 아니라 서버 메모리(CHANNEL_ITEMS)에 보관하는 구조이므로, 다시 열 때는
    비밀 헤더 인증·외부 저장소·사용자 구분을 먼저 갖춰야 합니다."""
    return JSONResponse(
        status_code=503,
        content={"detail": "카카오 채널 웹훅은 현재 비활성화되어 있습니다."},
    )
