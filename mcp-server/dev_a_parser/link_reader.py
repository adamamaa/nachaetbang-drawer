from collections import OrderedDict
from ipaddress import ip_address
import os
import re
from time import monotonic
from typing import Any
from urllib.parse import parse_qs, urlsplit, urlunsplit

import httpx

TREG_CALL_URL = "https://treg.to/call"
INSTAGRAM_TOOL = "scrapecreators.x.v1-instagram-post"
THREADS_TOOL = "scrapecreators.x.v1-threads-post"
X_TOOL = "scrapecreators.x.v1-twitter-tweet"
WEB_TOOL = "crawl4ai.web.scrape"
YOUTUBE_TOOL = "youtube.oembed"
YOUTUBE_OEMBED_URL = "https://www.youtube.com/oembed"
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}
YOUTUBE_SHORT_HOSTS = {"youtu.be", "www.youtu.be"}
YOUTUBE_VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
YOUTUBE_PATH_ID = re.compile(r"/(?:shorts|live|embed)/(?P<id>[A-Za-z0-9_-]{11})/?")
INSTAGRAM_HOSTS = {"instagram.com", "www.instagram.com", "m.instagram.com"}
THREADS_HOSTS = {"threads.com", "www.threads.com", "threads.net", "www.threads.net"}
X_HOSTS = {"x.com", "www.x.com", "mobile.x.com", "twitter.com", "www.twitter.com", "mobile.twitter.com"}
INSTAGRAM_POST_PATH = re.compile(r"/(?:[A-Za-z0-9_.]+/)?(?P<post>(?:p|reel|tv)/[A-Za-z0-9_-]+)/?")
THREADS_POST_PATH = re.compile(r"(?P<post>/@[A-Za-z0-9_.]+/post/[A-Za-z0-9_-]+)/?")
X_POST_PATH = re.compile(r"(?P<post>/(?:[A-Za-z0-9_]+|i/web)/status/[0-9]+)(?:/(?:photo|video)/[0-9]+)?/?")
MAX_CONTENT_LENGTH = 1500
CACHE_TTL_SECONDS = 3600
MAX_CACHE_SIZE = 256
LINK_CACHE: OrderedDict[str, tuple[float, str]] = OrderedDict()


def _youtube_video_id(host: str, parts: Any) -> str | None:
    if host in YOUTUBE_SHORT_HOSTS:
        candidate = parts.path.strip("/")
    elif parts.path in ("/watch", "/watch/"):
        candidate = parse_qs(parts.query).get("v", [""])[0]
    elif match := YOUTUBE_PATH_ID.fullmatch(parts.path):
        candidate = match["id"]
    else:
        return None
    return candidate if YOUTUBE_VIDEO_ID.fullmatch(candidate) else None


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

    if host in YOUTUBE_HOSTS or host in YOUTUBE_SHORT_HOSTS:
        if video_id := _youtube_video_id(host, parts):
            return YOUTUBE_TOOL, f"https://www.youtube.com/watch?v={video_id}"
    if host in INSTAGRAM_HOSTS:
        match = INSTAGRAM_POST_PATH.fullmatch(parts.path)
        if not match:
            return None
        return INSTAGRAM_TOOL, f"https://www.instagram.com/{match['post']}/"
    if host in THREADS_HOSTS and (match := THREADS_POST_PATH.fullmatch(parts.path)):
        return THREADS_TOOL, f"https://www.threads.com{match['post']}"
    if host in X_HOSTS and (match := X_POST_PATH.fullmatch(parts.path)):
        return X_TOOL, f"https://x.com{match['post']}"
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


def _nested_text(payload: dict[str, Any], *fields: str) -> str | None:
    value: Any = payload
    for field in fields:
        if not isinstance(value, dict):
            return None
        value = value.get(field)
    return (value.strip() or None) if isinstance(value, str) else None


def _threads_caption(payload: dict[str, Any]) -> str | None:
    return _nested_text(payload, "post", "caption", "text")


def _x_post_text(payload: dict[str, Any]) -> str | None:
    return _nested_text(payload, "note_tweet", "note_tweet_results", "result", "text") or _nested_text(
        payload, "legacy", "full_text"
    )


CONTENT_READERS = {
    INSTAGRAM_TOOL: _instagram_caption,
    THREADS_TOOL: _threads_caption,
    X_TOOL: _x_post_text,
    WEB_TOOL: _web_markdown,
}


async def _treg_content(tool: str, target_url: str) -> str | None:
    token = os.getenv("TREG_TOKEN", "").strip()
    if not token:
        return None

    try:
        async with httpx.AsyncClient(timeout=8.0, headers={"X-Treg-Token": token}) as client:
            endpoint = f"{TREG_CALL_URL}/{tool}"
            if tool == WEB_TOOL:
                response = await client.post(endpoint, json={"url": target_url, "format": "md"})
            else:
                params = {"url": target_url}
                if tool == INSTAGRAM_TOOL:
                    params["include_play_count"] = "false"
                response = await client.get(endpoint, params=params)
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError):
        return None

    if not isinstance(payload, dict) or payload.get("success") is False or payload.get("error"):
        return None
    return CONTENT_READERS[tool](payload)


async def _youtube_content(target_url: str) -> str | None:
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(YOUTUBE_OEMBED_URL, params={"url": target_url, "format": "json"})
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError):
        return None

    title = _nested_text(payload, "title")
    if not title:
        return None
    author = _nested_text(payload, "author_name")
    return f"유튜브 영상: {title}" + (f" · 채널: {author}" if author else "")


async def read_link(url: str) -> dict[str, Any]:
    """Treg API로 인스타그램·Threads·X의 공개 게시물이나 블로그/웹 본문을 불러옵니다.
    유튜브 영상 링크는 유튜브 공식 oEmbed로 영상 제목과 채널명을 가져옵니다(Treg 토큰 불필요).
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

    if tool == YOUTUBE_TOOL:
        content = await _youtube_content(target_url)
    else:
        content = await _treg_content(tool, target_url)
    if not content:
        return fallback

    content = content[:MAX_CONTENT_LENGTH]
    LINK_CACHE[target_url] = (monotonic() + CACHE_TTL_SECONDS, content)
    LINK_CACHE.move_to_end(target_url)
    if len(LINK_CACHE) > MAX_CACHE_SIZE:
        LINK_CACHE.popitem(last=False)
    return {"url": url, "status": "ok", "content": content}
