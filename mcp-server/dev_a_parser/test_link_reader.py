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
