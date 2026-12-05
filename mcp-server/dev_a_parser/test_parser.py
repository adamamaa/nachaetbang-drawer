import unittest

from .parser import parse_export


class ParseExportTests(unittest.TestCase):
    def test_pc_message_keeps_following_lines_and_urls(self):
        result = parse_export(
            "\ufeff나와의 채팅\r\n"
            "저장한 날짜 : 2026-12-05\r\n"
            "--------------- 2026년 12월 4일 금요일 ---------------\r\n"
            "[나] [오후 2:10] 이번 주 팝업 🎉\r\n"
            "\r\nhttps://example.com/popup\r\n"
            "[나] [오후 2:15] 별도 메모"
        )
        self.assertEqual(result["base_date"], "2026-12-05")
        self.assertEqual(result["total_count"], 2)
        self.assertEqual(result["items"][0], {
            "id": 1,
            "saved_on": "2026-12-04",
            "text": "이번 주 팝업 🎉\n\nhttps://example.com/popup",
            "urls": ["https://example.com/popup"],
        })

    def test_mobile_message_and_inline_date_change(self):
        result = parse_export(
            "2026. 12. 4. 오후 2:10, 나 : 전시 🖼️\n"
            "주소는 여의대로 108\n"
            "2026년 12월 5일 오전 9:00, 나 : https://example.com/exhibit"
        )
        self.assertEqual(
            [(item["saved_on"], item["text"]) for item in result["items"]],
            [("2026-12-04", "전시 🖼️\n주소는 여의대로 108"),
             ("2026-12-05", "https://example.com/exhibit")],
        )

    def test_sample_preserves_expected_count(self):
        result = parse_export(use_sample=True)
        self.assertEqual(result["base_date"], "2026-12-14")
        self.assertEqual(result["total_count"], 40)
