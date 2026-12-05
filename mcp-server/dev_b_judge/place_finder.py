import os
from typing import Any
from urllib.parse import quote

import httpx

PLACE_CACHE: dict[str, dict[str, Any]] = {}


async def find_place(place_name: str) -> dict[str, Any]:
    """카카오 로컬 API로 장소를 검색해 고정된 장소 ID, 주소, 카테고리, 전화번호, 카카오맵 링크를 반환합니다.
    동일 장소명은 메모리 캐시로 재사용해 응답 속도와 재현성을 보장합니다.
    """
    key = place_name.strip()
    if not key:
        return {"found": False, "error": "장소명이 비어 있습니다."}

    if key in PLACE_CACHE:
        return PLACE_CACHE[key]

    kakao_key = os.environ.get("KAKAO_REST_API_KEY", "")
    if not kakao_key:
        query = quote(key)
        return {
            "found": False,
            "place_name": key,
            "kakao_map_url": f"https://map.kakao.com/link/search/{query}",
            "note": "KAKAO_REST_API_KEY 미설정으로 카카오맵 검색 링크를 반환했습니다.",
        }

    url = "https://dapi.kakao.com/v2/local/search/keyword.json"
    headers = {"Authorization": f"KakaoAK {kakao_key}"}
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(url, headers=headers, params={"query": key, "size": 1})
            resp.raise_for_status()
            docs = resp.json().get("documents", [])
            if not docs:
                query = quote(key)
                result = {
                    "found": False,
                    "place_name": key,
                    "kakao_map_url": f"https://map.kakao.com/link/search/{query}",
                }
                PLACE_CACHE[key] = result
                return result

            doc = docs[0]
            result = {
                "found": True,
                "place_id": doc.get("id"),
                "place_name": doc.get("place_name"),
                "category": doc.get("category_name"),
                "address": doc.get("road_address_name") or doc.get("address_name"),
                "phone": doc.get("phone") or "정보 없음",
                "kakao_map_url": doc.get("place_url"),
            }
            PLACE_CACHE[key] = result
            return result
    except Exception as exc:
        query = quote(key)
        return {
            "found": False,
            "place_name": key,
            "kakao_map_url": f"https://map.kakao.com/link/search/{query}",
            "note": f"카카오 로컬 API 호출 오류({type(exc).__name__})로 검색 링크를 반환했습니다.",
        }
