from collections import OrderedDict
from ipaddress import ip_address
import os
import re
from time import monotonic
from typing import Any
from urllib.parse import parse_qs, unquote_plus, urljoin, urlsplit, urlunsplit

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
MAP_TOOL = "map.label"
MAP_SHORT_TOOL = "map.short_link"
MAP_SHORT_HOSTS = {"naver.me", "kko.to", "maps.app.goo.gl"}
NAVER_MAP_HOSTS = {"map.naver.com", "m.map.naver.com", "m.place.naver.com", "pcmap.place.naver.com"}
KAKAO_MAP_HOSTS = {
    "map.kakao.com", "m.map.kakao.com", "place.map.kakao.com", "applink.map.kakao.com",
    "map.daum.net", "m.map.daum.net",
}
GOOGLE_MAPS_HOSTS = {"maps.google.com", "maps.google.co.kr"}
GOOGLE_HOSTS = {"google.com", "www.google.com", "google.co.kr", "www.google.co.kr"}
GOOGLE_PLACE_PATH = re.compile(r"/maps/place/(?P<name>[^/]+)")
MAP_LABEL = "{} 장소 링크입니다. 가게 이름은 함께 저장된 메시지 내용을 확인하세요."
INSTAGRAM_HOSTS = {"instagram.com", "www.instagram.com", "m.instagram.com"}
THREADS_HOSTS = {"threads.com", "www.threads.com", "threads.net", "www.threads.net"}
X_HOSTS = {"x.com", "www.x.com", "mobile.x.com", "twitter.com", "www.twitter.com", "mobile.twitter.com"}
INSTAGRAM_POST_PATH = re.compile(r"/(?:[A-Za-z0-9_.]+/)?(?P<post>(?:p|reel|tv)/[A-Za-z0-9_-]+)/?")
THREADS_POST_PATH = re.compile(r"(?P<post>(?:/@[A-Za-z0-9_.]+/post/|/t/)[A-Za-z0-9_-]+)(?:/media)?/?")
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


def _google_place_name(path: str) -> str | None:
    match = GOOGLE_PLACE_PATH.match(path)
    if not match:
        return None
    name = unquote_plus(match["name"]).strip()
    return name if any(char.isalpha() for char in name) else None


def _map_label(url: str) -> str | None:
    """지도 페이지를 열지 않고 주소만 보고 지도 링크 안내 문구를 만듭니다."""
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").rstrip(".").lower()
    except ValueError:
        return None
    if parts.scheme not in {"http", "https"}:
        return None
    if host in NAVER_MAP_HOSTS:
        return MAP_LABEL.format("네이버 지도")
    if host in KAKAO_MAP_HOSTS:
        return MAP_LABEL.format("카카오맵")
    if host in GOOGLE_MAPS_HOSTS or (
        host in GOOGLE_HOSTS and (parts.path == "/maps" or parts.path.startswith("/maps/"))
    ):
        name = _google_place_name(parts.path)
        return f"구글 지도 장소: {name}" if name else MAP_LABEL.format("구글 지도")
    return None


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

    canonical = urlunsplit((parts.scheme, host, parts.path or "/", parts.query, ""))
    if host in MAP_SHORT_HOSTS:
        return MAP_SHORT_TOOL, canonical
    if _map_label(canonical):
        return MAP_TOOL, canonical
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
    return WEB_TOOL, canonical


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
    return (
        _nested_text(payload, "post", "caption", "text")
        or _nested_text(payload, "data", "post", "caption", "text")
        or _nested_text(payload, "data", "caption", "text")
        or _nested_text(payload, "caption", "text")
        or _nested_text(payload, "post", "text")
        or _nested_text(payload, "data", "text")
    )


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


TREG_RETRY_STATUS_CODES = {401, 402, 403, 429}


def _treg_tokens() -> list[str]:
    tokens = []
    for key in ("TREG_TOKEN", "TREG_TOKEN_BACKUP"):
        value = os.getenv(key, "").strip()
        if value and value not in tokens:
            tokens.append(value)
    return tokens


async def _treg_content(tool: str, target_url: str) -> str | None:
    tokens = _treg_tokens()
    if not tokens:
        return None

    endpoint = f"{TREG_CALL_URL}/{tool}"
    req_timeout = 18.0 if tool in (THREADS_TOOL, INSTAGRAM_TOOL, X_TOOL) else 12.0
    for token in tokens:
        try:
            async with httpx.AsyncClient(timeout=req_timeout, headers={"X-Treg-Token": token}) as client:
                if tool == WEB_TOOL:
                    response = await client.post(endpoint, json={"url": target_url, "format": "md"})
                else:
                    params = {"url": target_url}
                    if tool == INSTAGRAM_TOOL:
                        params["include_play_count"] = "false"
                    response = await client.get(endpoint, params=params)
                if response.status_code in TREG_RETRY_STATUS_CODES:
                    continue
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError):
            return None

        if not isinstance(payload, dict) or payload.get("success") is False or payload.get("error"):
            return None
        return CONTENT_READERS[tool](payload)
    return None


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


async def _short_link_location(url: str) -> str | None:
    """단축 링크가 가리키는 다음 주소(Location 헤더)만 읽고, 그 주소로 이동하지는 않습니다."""
    try:
        async with httpx.AsyncClient(timeout=3.0, follow_redirects=False) as client:
            response = await client.get(url)
    except httpx.HTTPError:
        return None
    location = response.headers.get("location")
    return urljoin(url, location) if response.is_redirect and location else None


async def read_link(url: str) -> dict[str, Any]:
    """Treg API로 인스타그램·Threads·X의 공개 게시물이나 블로그/웹 본문을 불러옵니다.
    유튜브 영상 링크는 유튜브 공식 oEmbed로 영상 제목과 채널명을 가져옵니다(Treg 토큰 불필요).
    네이버·카카오·구글 지도 링크는 지도 페이지를 열지 않고 주소만 보고 안내 문구를 만듭니다.
    단축 링크(naver.me·kko.to·maps.app.goo.gl)는 다음 주소만 한 번 확인하고, 지도가 아니면 기존 방식으로 읽습니다.
    동일 URL은 메모리 캐시로 재사용하며, 실패 시 안전 안내 문구를 반환합니다.
    """
    fallback = {"url": url, "status": "fallback", "message": "링크는 보관했어요, 캡션을 붙여 주세요"}
    if "sample_only_link_" in url:
        return fallback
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
    elif tool == MAP_TOOL:
        content = _map_label(target_url)
    elif tool == MAP_SHORT_TOOL:
        location = await _short_link_location(target_url)
        if location is None:
            content = None
        else:
            content = _map_label(location) or await _treg_content(WEB_TOOL, target_url)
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
