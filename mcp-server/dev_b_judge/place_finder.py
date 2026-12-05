import os
from typing import Any
from urllib.parse import quote

import httpx

KAKAO_REST_API_KEY = os.environ.get("KAKAO_REST_API_KEY", "")


async def find_place(place_name: str) -> dict[str, Any]:
    """카카오 로컬 API로 장소를 검색해 고정된 장소 ID, 주소, 카테고리, 전화번호, 카카오맵 링크를 반환합니다."""
    if not KAKAO_REST_API_KEY:
        query = quote(place_name)
        return {
            "place_name": place_name,
            "kakao_map_url": f"https://map.kakao.com/link/search/{query}",
            "note": "KAKAO_REST_API_KEY 미설정으로 검색 링크를 반환했습니다.",
        }

    url = "https://dapi.kakao.com/v2/local/search/keyword.json"
    headers = {"Authorization": f"KakaoAK {KAKAO_REST_API_KEY}"}
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(url, headers=headers, params={"query": place_name, "size": 1})
        resp.raise_for_status()
        docs = resp.json().get("documents", [])
        if not docs:
            return {"place_name": place_name, "found": False}
        doc = docs[0]
        return {
            "found": True,
            "place_id": doc.get("id"),
            "place_name": doc.get("place_name"),
            "category": doc.get("category_name"),
            "address": doc.get("road_address_name") or doc.get("address_name"),
            "phone": doc.get("phone"),
            "kakao_map_url": doc.get("place_url"),
        }
