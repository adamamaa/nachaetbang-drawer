import json
import os
import unittest
from unittest.mock import patch

import httpx

from . import link_reader


class ReadLinkTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        link_reader.LINK_CACHE.clear()
        self.addCleanup(link_reader.LINK_CACHE.clear)
        token = patch.dict(os.environ, {"TREG_TOKEN": "test-token"})
        token.start()
        self.addCleanup(token.stop)

    def mock_client(self, handler):
        client_class = httpx.AsyncClient
        return patch.object(
            link_reader.httpx,
            "AsyncClient",
            side_effect=lambda **options: client_class(transport=httpx.MockTransport(handler), **options),
        )

    async def test_instagram_caption_and_cache(self):
        calls = []
        canonical = "https://www.instagram.com/reel/SampleId/"

        def handle(request):
            calls.append(request)
            self.assertEqual(request.method, "GET")
            self.assertEqual(request.url.path, "/call/scrapecreators.x.v1-instagram-post")
            self.assertEqual(request.url.params["url"], canonical)
            self.assertEqual(request.headers["X-Treg-Token"], "test-token")
            return httpx.Response(200, json={"data": {"xdt_shortcode_media": {
                "edge_media_to_caption": {"edges": [None, {"node": {}}, {"node": {"text": "행사 안내 🎉"}}]},
                "edge_media_to_comment": {"edges": [{"node": {"text": "댓글 제외"}}]},
            }}})

        original = "https://instagram.com/example.user/reel/SampleId?igsh=tracking"
        with self.mock_client(handle):
            self.assertEqual(await link_reader.read_link(original), {
                "url": original, "status": "ok", "content": "행사 안내 🎉",
            })
            self.assertEqual((await link_reader.read_link(canonical))["url"], canonical)
        self.assertEqual(len(calls), 1)

    async def test_threads_reads_post_caption_and_reuses_cache_across_domains(self):
        original = "https://threads.net/@sample.user/post/SampleId/?xmt=tracking"
        canonical = "https://www.threads.com/@sample.user/post/SampleId"
        calls = []

        def handle(request):
            calls.append(request)
            self.assertEqual(request.method, "GET")
            self.assertEqual(request.url.path, "/call/scrapecreators.x.v1-threads-post")
            self.assertEqual(dict(request.url.params), {"url": canonical})
            return httpx.Response(200, json={
                "post": {"caption": {"text": "전시 안내\n예약은 금요일까지"}},
                "comments": [{"caption": {"text": "댓글"}}],
                "threadItems": [{"caption": {"text": "이어지는 글"}}],
            })

        with self.mock_client(handle):
            self.assertEqual(await link_reader.read_link(original), {
                "url": original, "status": "ok", "content": "전시 안내\n예약은 금요일까지",
            })
            self.assertEqual((await link_reader.read_link(canonical))["url"], canonical)
        self.assertEqual(len(calls), 1)

    async def test_x_normalizes_twitter_media_links_and_reads_post_text(self):
        original = "https://mobile.twitter.com/sample/status/123/photo/1?s=20"
        canonical = "https://x.com/sample/status/123"
        calls = []

        def handle(request):
            calls.append(request)
            self.assertEqual(request.method, "GET")
            self.assertEqual(request.url.path, "/call/scrapecreators.x.v1-twitter-tweet")
            self.assertEqual(dict(request.url.params), {"url": canonical})
            return httpx.Response(200, json={"legacy": {"full_text": "팝업 일정 📍"}})

        with self.mock_client(handle):
            self.assertEqual(await link_reader.read_link(original), {
                "url": original, "status": "ok", "content": "팝업 일정 📍",
            })
            self.assertEqual((await link_reader.read_link(canonical))["content"], "팝업 일정 📍")
        self.assertEqual(len(calls), 1)

    async def test_x_prefers_long_post_text_when_returned(self):
        payload = {
            "legacy": {"full_text": "짧은 미리보기"},
            "note_tweet": {"note_tweet_results": {"result": {"text": "긴 게시물 본문"}}},
        }
        with self.mock_client(lambda request: httpx.Response(200, json=payload)):
            result = await link_reader.read_link("https://x.com/i/web/status/123")
        self.assertEqual(result["content"], "긴 게시물 본문")

    async def test_social_posts_with_no_text_keep_the_existing_fallback(self):
        responses = iter([
            httpx.Response(200, json={"post": {"caption": None}, "comments": [{"caption": {"text": "댓글"}}]}),
            httpx.Response(200, json={"legacy": {"full_text": "  "}}),
        ])
        with self.mock_client(lambda request: next(responses)):
            for url in ("https://threads.com/@sample/post/abc", "https://x.com/sample/status/123"):
                self.assertEqual(await link_reader.read_link(url), {
                    "url": url, "status": "fallback", "message": "링크는 보관했어요, 캡션을 붙여 주세요",
                })

    async def test_blog_markdown_and_cache_expiry(self):
        url = "https://blog.example.com/article?no=1"
        calls = []

        def handle(request):
            calls.append(request)
            self.assertEqual(request.method, "POST")
            self.assertEqual(request.url.path, "/call/crawl4ai.web.scrape")
            self.assertEqual(json.loads(request.content), {"url": url, "format": "md"})
            return httpx.Response(200, json={"data": {"markdown": "# 제목\n\n블로그 본문"}, "credits": 2})

        with self.mock_client(handle), patch.object(link_reader, "monotonic", return_value=10) as clock:
            self.assertEqual((await link_reader.read_link(url))["content"], "# 제목\n\n블로그 본문")
            await link_reader.read_link(url)
            clock.return_value += link_reader.CACHE_TTL_SECONDS
            await link_reader.read_link(url)
        self.assertEqual(len(calls), 2)

    async def test_failures_are_not_cached(self):
        url = "https://blog.example.com/article"
        responses = iter([
            httpx.Response(429),
            httpx.Response(200, json={"markdown": "   "}),
            httpx.Response(200, json={"markdown": "확인된 본문"}),
        ])
        with self.mock_client(lambda request: next(responses)):
            self.assertEqual((await link_reader.read_link(url))["status"], "fallback")
            self.assertEqual((await link_reader.read_link(url))["status"], "fallback")
            self.assertEqual((await link_reader.read_link(url))["content"], "확인된 본문")

    async def test_invalid_inputs_and_missing_token_avoid_api(self):
        def unexpected(request):
            self.fail(f"Unexpected request to {request.url.host}")

        with self.mock_client(unexpected):
            for url in ("file:///test", "http://127.0.0.1/a", "https://instagram.com/profile"):
                self.assertEqual((await link_reader.read_link(url))["status"], "fallback")
            with patch.dict(os.environ, {"TREG_TOKEN": ""}):
                self.assertEqual((await link_reader.read_link("https://example.com"))["status"], "fallback")
