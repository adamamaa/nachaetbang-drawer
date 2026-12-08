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
        token = patch.dict(os.environ, {"TREG_TOKEN": "test-token", "TREG_TOKEN_BACKUP": ""})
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

    async def test_youtube_reads_title_and_channel_through_oembed(self):
        canonical = "https://www.youtube.com/watch?v=jNQXAC9IVRw"
        calls = []

        def handle(request):
            calls.append(request)
            self.assertEqual(request.method, "GET")
            self.assertEqual(request.url.host, "www.youtube.com")
            self.assertEqual(request.url.path, "/oembed")
            self.assertEqual(dict(request.url.params), {"url": canonical, "format": "json"})
            self.assertNotIn("X-Treg-Token", request.headers)
            return httpx.Response(200, json={"title": "성수 팝업 투어", "author_name": "나챗방TV", "type": "video"})

        expected = "유튜브 영상: 성수 팝업 투어 · 채널: 나챗방TV"
        urls = (
            "https://www.youtube.com/watch?v=jNQXAC9IVRw&si=tracking",
            "https://youtu.be/jNQXAC9IVRw?si=tracking",
            "https://youtube.com/shorts/jNQXAC9IVRw",
        )
        with self.mock_client(handle):
            for url in urls:
                self.assertEqual(await link_reader.read_link(url), {
                    "url": url, "status": "ok", "content": expected,
                })
        self.assertEqual(len(calls), 1)

    async def test_youtube_does_not_need_treg_token(self):
        payload = {"title": "Me at the zoo", "author_name": "jawed"}
        with patch.dict(os.environ, {"TREG_TOKEN": ""}), \
                self.mock_client(lambda request: httpx.Response(200, json=payload)):
            result = await link_reader.read_link("https://youtu.be/jNQXAC9IVRw")
        self.assertEqual(result["content"], "유튜브 영상: Me at the zoo · 채널: jawed")

    async def test_missing_youtube_video_falls_back_and_is_not_cached(self):
        url = "https://www.youtube.com/watch?v=AAAAAAAAAAA"
        responses = iter([
            httpx.Response(404),
            httpx.Response(200, json={"title": "다시 공개된 영상"}),
        ])
        with self.mock_client(lambda request: next(responses)):
            self.assertEqual((await link_reader.read_link(url))["status"], "fallback")
            self.assertEqual((await link_reader.read_link(url))["content"], "유튜브 영상: 다시 공개된 영상")

    async def test_naver_kakao_and_daum_map_links_are_labeled_without_requests(self):
        def unexpected(request):
            self.fail(f"Unexpected request to {request.url}")

        cases = {
            "https://map.naver.com/p/entry/place/16334467": "네이버 지도",
            "https://m.place.naver.com/restaurant/16334467/home": "네이버 지도",
            "https://place.map.kakao.com/1301585708": "카카오맵",
            "https://map.daum.net/?itemId=1301585708": "카카오맵",
        }
        with patch.dict(os.environ, {"TREG_TOKEN": ""}), self.mock_client(unexpected):
            for url, service in cases.items():
                self.assertEqual(await link_reader.read_link(url), {
                    "url": url, "status": "ok", "content": link_reader.MAP_LABEL.format(service),
                })

    async def test_map_short_links_read_only_the_redirect_header(self):
        google_place = (
            "https://www.google.com/maps/place/%EB%8C%80%EA%B5%AC%EA%B4%91%EC%97%AD%EC%8B%9C+"
            "%EC%88%98%EC%84%B1%EA%B5%AC+%EB%B2%94%EC%96%B4%EC%B2%9C%EB%A1%9C+151-6+%EB%A1%9C%EC%8F%98/data=!4m2"
        )
        redirects = {
            "naver.me": "https://map.naver.com?app=Y&pinType=site&pinId=16334467",
            "kko.to": "https://applink.map.kakao.com/place?id=1301585708",
            "maps.app.goo.gl": google_place,
        }
        calls = []

        def handle(request):
            calls.append(request)
            self.assertEqual(request.method, "GET")
            self.assertNotIn("X-Treg-Token", request.headers)
            return httpx.Response(302, headers={"Location": redirects[request.url.host]})

        expected = {
            "https://naver.me/GO6Do7i8": link_reader.MAP_LABEL.format("네이버 지도"),
            "https://kko.to/RzGQ6UWWOe": link_reader.MAP_LABEL.format("카카오맵"),
            "https://maps.app.goo.gl/Uuqmpcsno5ZGcphS6?g_st=akt": "구글 지도 장소: 대구광역시 수성구 범어천로 151-6 로쏘",
        }
        with self.mock_client(handle):
            for url, content in expected.items():
                self.assertEqual(await link_reader.read_link(url), {"url": url, "status": "ok", "content": content})
        self.assertEqual([request.url.host for request in calls], ["naver.me", "kko.to", "maps.app.goo.gl"])

    async def test_direct_google_maps_links_need_no_request(self):
        def unexpected(request):
            self.fail(f"Unexpected request to {request.url}")

        cases = {
            "https://www.google.com/maps/place/Losso/@35.85,128.62,17z": "구글 지도 장소: Losso",
            "https://www.google.com/maps/place/35.85,128.62": link_reader.MAP_LABEL.format("구글 지도"),
            "https://maps.google.com/?q=35.85,128.62": link_reader.MAP_LABEL.format("구글 지도"),
        }
        with self.mock_client(unexpected):
            for url, content in cases.items():
                self.assertEqual((await link_reader.read_link(url))["content"], content)

    async def test_short_link_to_non_map_page_keeps_existing_treg_flow(self):
        url = "https://naver.me/BlogPost"
        calls = []

        def handle(request):
            calls.append(request)
            if request.url.host == "naver.me":
                return httpx.Response(302, headers={"Location": "https://blog.naver.com/sample/123"})
            self.assertEqual(request.url.path, "/call/crawl4ai.web.scrape")
            self.assertEqual(json.loads(request.content), {"url": url, "format": "md"})
            return httpx.Response(200, json={"markdown": "블로그 본문"})

        with self.mock_client(handle):
            self.assertEqual((await link_reader.read_link(url))["content"], "블로그 본문")
        self.assertEqual([request.url.host for request in calls], ["naver.me", "treg.to"])

    async def test_unresolved_map_short_link_falls_back_without_treg(self):
        calls = []

        def handle(request):
            calls.append(request)
            return httpx.Response(404)

        with self.mock_client(handle):
            self.assertEqual((await link_reader.read_link("https://kko.to/missing"))["status"], "fallback")
        self.assertEqual(len(calls), 1)

    async def test_treg_backup_token_used_when_primary_exhausted(self):
        used_tokens = []

        def handle(request):
            token = request.headers["X-Treg-Token"]
            used_tokens.append(token)
            if token == "primary-token":
                return httpx.Response(402, json={"error": "insufficient_credits"})
            return httpx.Response(200, json={"markdown": "예비 키로 읽은 본문"})

        with patch.dict(os.environ, {"TREG_TOKEN": "primary-token", "TREG_TOKEN_BACKUP": "backup-token"}):
            with self.mock_client(handle):
                res = await link_reader.read_link("https://blog.naver.com/sample/999")
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["content"], "예비 키로 읽은 본문")
        self.assertEqual(used_tokens, ["primary-token", "backup-token"])

    async def test_treg_backup_token_not_used_on_server_error(self):
        used_tokens = []

        def handle(request):
            used_tokens.append(request.headers["X-Treg-Token"])
            return httpx.Response(500)

        with patch.dict(os.environ, {"TREG_TOKEN": "primary-token", "TREG_TOKEN_BACKUP": "backup-token"}):
            with self.mock_client(handle):
                res = await link_reader.read_link("https://blog.naver.com/sample/500")
        self.assertEqual(res["status"], "fallback")
        self.assertEqual(used_tokens, ["primary-token"])

    async def test_threads_supports_data_caption_schema_and_short_t_path(self):
        def handle(request):
            self.assertEqual(request.url.path, "/call/scrapecreators.x.v1-threads-post")
            return httpx.Response(200, json={"success": True, "data": {"caption": {"text": "Game Agent Skill 공개"}}})

        with self.mock_client(handle):
            res1 = await link_reader.read_link("https://www.threads.com/@choi.openai/post/DggXf3-AHHF?xmt=abc&slof=1")
            res2 = await link_reader.read_link("https://www.threads.net/t/DggXf3-AHHF")
        self.assertEqual(res1["content"], "Game Agent Skill 공개")
        self.assertEqual(res2["content"], "Game Agent Skill 공개")
