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

    def test_ios_time_only_message_uses_day_heading_and_removes_media_lines(self):
        result = parse_export(
            "나와의 채팅\n"
            "저장한 날짜 : 2026년 12월 5일 오전 9:00\n"
            "2026년 12월 4일 금요일\n"
            "오후 2:10, 나 : 사진전 🎉\n"
            "사진 3장\n"
            "이모티콘을 본 뒤 https://example.com/popup\n"
            "오후 2:11, 나 : 사진\n"
            "오후 2:12, 나 : 이모티콘\n"
            "2026년 12월 5일 토요일\n"
            "오전 8:30, 나 : 별도 메모"
        )
        self.assertEqual(result["base_date"], "2026-12-05")
        self.assertEqual(
            result["items"],
            [
                {
                    "id": 1,
                    "saved_on": "2026-12-04",
                    "text": "사진전 🎉\n이모티콘을 본 뒤 https://example.com/popup",
                    "urls": ["https://example.com/popup"],
                },
                {"id": 2, "saved_on": "2026-12-05", "text": "별도 메모", "urls": []},
            ],
        )

    def test_english_ios_and_pc_message_dates(self):
        result = parse_export(
            "Talk_2026.12.5 10:20.txt\n"
            "Date Saved : Dec 5, 2026 at 10:38\n"
            "Thursday, December 3, 2026\n"
            "Dec 3, 2026 at 19:12, 나 : Photo\n"
            "Dec 3, 2026 at 19:13, 나 : 메모\n"
            "--------------- Friday, December 4, 2026 ---------------\n"
            "[나] [20:36] 다음 날 메모"
        )
        self.assertEqual(result["base_date"], "2026-12-05")
        self.assertEqual(
            [(item["saved_on"], item["text"]) for item in result["items"]],
            [("2026-12-03", "메모"), ("2026-12-04", "다음 날 메모")],
        )

    def test_date_in_message_body_does_not_override_export_header(self):
        result = parse_export(
            "나와의 채팅\n"
            "저장한 날짜 : 2026년 12월 5일 오전 9:00\n"
            "2026년 12월 4일 금요일\n"
            "오후 2:10, 나 : 이전 파일 메모\n"
            "저장한 날짜 : 2030-01-01"
        )
        self.assertEqual(result["base_date"], "2026-12-05")
        self.assertEqual(result["items"][0]["text"], "이전 파일 메모\n저장한 날짜 : 2030-01-01")

    def test_mac_csv_keeps_quoted_multiline_messages(self):
        result = parse_export(
            '\ufeffDate,User,Message\r\n'
            '2026-12-04 20:36:00,"나","팝업, ""예약"" 🎉\r\n'
            '사진\r\nhttps://example.com/popup"\r\n'
            '2026-12-04 20:37:00,"나","이모티콘"\r\n'
            '2026-12-04 20:38:00,,"시스템 알림"\r\n'
            '2026-12-04T16:30:00+00:00,"나","다음 날 메모"'
        )
        self.assertEqual(
            result["items"],
            [
                {
                    "id": 1,
                    "saved_on": "2026-12-04",
                    "text": '팝업, "예약" 🎉\nhttps://example.com/popup',
                    "urls": ["https://example.com/popup"],
                },
                {"id": 2, "saved_on": "2026-12-05", "text": "다음 날 메모", "urls": []},
            ],
        )

    def test_sample_preserves_expected_count(self):
        result = parse_export(use_sample=True)
        self.assertEqual(result["base_date"], "2026-12-14")
        self.assertEqual(result["total_count"], 40)
