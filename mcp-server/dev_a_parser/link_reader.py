from collections import OrderedDict
from ipaddress import ip_address
import os
import re
from time import monotonic
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import httpx

TREG_CALL_URL = "https://treg.to/call"
INSTAGRAM_TOOL = "scrapecreators.x.v1-instagram-post"
WEB_TOOL = "crawl4ai.web.scrape"
INSTAGRAM_HOSTS = {"instagram.com", "www.instagram.com", "m.instagram.com"}
INSTAGRAM_POST_PATH = re.compile(r"/(?:[A-Za-z0-9_.]+/)?(?P<post>(?:p|reel|tv)/[A-Za-z0-9_-]+)/?")
MAX_CONTENT_LENGTH = 1500
CACHE_TTL_SECONDS = 3600
MAX_CACHE_SIZE = 256
LINK_CACHE: OrderedDict[str, tuple[float, str]] = OrderedDict()


def _request_target(url: str) -> tuple[str, str] | None:
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").rstrip(".").lower()
        if (
            parts.scheme not in {"http", "https"}
            or "." not in host
            or host.endswith((".local", ".localhost", ".internal"))
            or parts.username is not None
            or parts.password is not None
            or parts.port not in (None, 443 if parts.scheme == "https" else 80)
            or any(char.isspace() or ord(char) < 32 or char == "\\" for char in url)
        ):
            return None
    except ValueError:
        return None

    try:
        literal_address = ip_address(host)
    except ValueError:
        pass
    else:
        if not literal_address.is_global:
            return None

    if host in INSTAGRAM_HOSTS:
        match = INSTAGRAM_POST_PATH.fullmatch(parts.path)
        if not match:
            return None
        return INSTAGRAM_TOOL, f"https://www.instagram.com/{match['post']}/"
    return WEB_TOOL, urlunsplit((parts.scheme, host, parts.path or "/", parts.query, ""))


def _instagram_caption(payload: dict[str, Any]) -> str | None:
    try:
        edges = payload["data"]["xdt_shortcode_media"]["edge_media_to_caption"]["edges"]
    except (KeyError, TypeError):
        return None
    if not isinstance(edges, list):
        return None

    captions = []
    for edge in edges:
        node = edge.get("node") if isinstance(edge, dict) else None
        text = node.get("text") if isinstance(node, dict) else None
        if isinstance(text, str) and (caption := text.strip()):
            captions.append(caption)
    return "\n".join(captions) or None


def _web_markdown(payload: dict[str, Any]) -> str | None:
    data = payload.get("data")
    candidates = (payload.get("markdown"), data.get("markdown") if isinstance(data, dict) else None)
    return next((text.strip() for text in candidates if isinstance(text, str) and text.strip()), None)


async def read_link(url: str) -> dict[str, Any]:
    """Treg API로 인스타 게시물 캡션이나 블로그/웹 본문을 불러옵니다.
    동일 URL은 메모리 캐시로 재사용하며, 실패 시 안전 안내 문구를 반환합니다.
    """
    fallback = {"url": url, "status": "fallback", "message": "링크는 보관했어요, 캡션을 붙여 주세요"}
    target = _request_target(url.strip())
    if target is None:
        return fallback
    tool, target_url = target
    cached = LINK_CACHE.get(target_url)
    if cached and cached[0] > monotonic():
        LINK_CACHE.move_to_end(target_url)
        return {"url": url, "status": "ok", "content": cached[1]}
    LINK_CACHE.pop(target_url, None)

    token = os.getenv("TREG_TOKEN", "").strip()
    if not token:
        return fallback

    try:
        async with httpx.AsyncClient(timeout=8.0, headers={"X-Treg-Token": token}) as client:
            endpoint = f"{TREG_CALL_URL}/{tool}"
            if tool == INSTAGRAM_TOOL:
                response = await client.get(endpoint, params={"url": target_url, "include_play_count": "false"})
            else:
                response = await client.post(endpoint, json={"url": target_url, "format": "md"})
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError):
        return fallback

    if not isinstance(payload, dict) or payload.get("success") is False or payload.get("error"):
        return fallback
    content = _instagram_caption(payload) if tool == INSTAGRAM_TOOL else _web_markdown(payload)
    if not content:
        return fallback

    content = content[:MAX_CONTENT_LENGTH]
    LINK_CACHE[target_url] = (monotonic() + CACHE_TTL_SECONDS, content)
    LINK_CACHE.move_to_end(target_url)
    if len(LINK_CACHE) > MAX_CACHE_SIZE:
        LINK_CACHE.popitem(last=False)
    return {"url": url, "status": "ok", "content": content}
