import os
from typing import Any

import httpx

TREG_TOKEN = os.environ.get("TREG_TOKEN", "")
LINK_CACHE: dict[str, dict[str, Any]] = {}


async def read_link(url: str) -> dict[str, Any]:
    """Treg API로 인스타 게시물 캡션이나 블로그/웹 본문을 불러옵니다.
    동일 URL은 메모리 캐시로 재사용하며, 실패 시 안전 안내 문구를 반환합니다.
    """
    if url in LINK_CACHE:
        return LINK_CACHE[url]

    if not TREG_TOKEN:
        return {
            "url": url,
            "status": "fallback",
            "message": "링크는 보관했어요, 캡션을 붙여 주세요",
        }

    # TODO(개발 A): instagram.com URL은 treg.to 인스타 전용 프로바이더(ScrapeCreators 등)로 분기
    tool_endpoint = "https://treg.to/call/crawl4ai.scrape"

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                tool_endpoint,
                headers={"X-Treg-Token": TREG_TOKEN},
                json={"url": url},
            )
            if resp.status_code == 200:
                data = resp.json()
                result = {"url": url, "status": "ok", "content": str(data)[:1500]}
                LINK_CACHE[url] = result
                return result
    except Exception:
        pass

    return {
        "url": url,
        "status": "fallback",
        "message": "링크는 보관했어요, 캡션을 붙여 주세요",
    }
