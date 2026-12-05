"""Run Dev A's opt-in checks against public links and test chat exports."""

import argparse
import asyncio
from getpass import getpass
import os
from pathlib import Path
from unittest.mock import patch

from . import link_reader
from .parser import parse_export

SAMPLE_MESSAGE = "개발 A 확인 🎉\nhttps://example.com/dev-a-check"
SAMPLE_URL = "https://example.com/dev-a-check"
PLATFORMS = ("iphone", "android", "pc", "mac")


def verify_export(platform: str, path: Path) -> bool:
    try:
        payload = path.read_bytes()
        encoding = "utf-16" if payload.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
        text = payload.decode(encoding)
    except (OSError, UnicodeError):
        print(f"{platform}: FAIL (텍스트 파일을 읽을 수 없습니다)")
        return False
    if not text.strip():
        print(f"{platform}: FAIL (빈 파일입니다)")
        return False

    result = parse_export(raw_text=text)
    matches = [
        item for item in result.get("items", [])
        if item["text"] == SAMPLE_MESSAGE and item["urls"] == [SAMPLE_URL]
    ]
    if len(matches) != 1:
        print(f"{platform}: FAIL (테스트 메시지의 줄바꿈·이모지·URL이 한 항목으로 확인되지 않았습니다)")
        return False
    print(f"{platform}: PASS ({result['total_count']}건, 테스트 메시지 확인)")
    return True


async def verify_links(urls: list[str]) -> bool:
    results = []
    for index, url in enumerate(urls, start=1):
        result = await link_reader.read_link(url)
        if result.get("status") != "ok" or not result.get("content"):
            print(f"공개 링크 {index}: FAIL (본문 없음 또는 Treg 요청 실패)")
            results.append(False)
            continue
        with patch.object(link_reader.httpx, "AsyncClient", side_effect=AssertionError("cache miss")):
            try:
                cached = await link_reader.read_link(url)
            except AssertionError:
                cached = {}
        valid = cached == result
        status = "PASS" if valid else "FAIL"
        print(f"공개 링크 {index}: {status} (본문 {len(result['content'])}자, 캐시 {'확인' if valid else '미확인'})")
        results.append(valid)
    return all(results)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--links", nargs=5, metavar="URL",
                        help="공개 인스타 게시물 3개와 공개 블로그 글 2개를 입력합니다. Treg 실호출이 발생합니다.")
    for platform in PLATFORMS:
        parser.add_argument(f"--{platform}", type=Path, metavar="FILE")
    args = parser.parse_args()
    exports = {platform: getattr(args, platform) for platform in PLATFORMS}
    if not args.links and not any(exports.values()):
        parser.print_help()
        return 2
    results = [verify_export(platform, path) for platform, path in exports.items() if path is not None]

    if args.links:
        targets = [link_reader._request_target(url.strip()) for url in args.links]
        if (
            any(target is None for target in targets)
            or len({target for target in targets if target is not None}) != 5
            or sum(target is not None and target[0] == link_reader.INSTAGRAM_TOOL for target in targets) != 3
        ):
            parser.error("서로 다른 공개 인스타 게시물 3개와 블로그 글 2개를 입력해 주세요.")
        if not os.getenv("TREG_TOKEN", "").strip():
            token = getpass("Treg 토큰 (화면에 표시되지 않습니다): ").strip()
            if not token:
                parser.error("Treg 실호출에는 토큰이 필요합니다.")
            os.environ["TREG_TOKEN"] = token
        results.append(asyncio.run(verify_links(args.links)))
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
