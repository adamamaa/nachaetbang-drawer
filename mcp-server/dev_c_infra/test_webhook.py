import unittest

from fastapi.testclient import TestClient

from dev_c_infra import CHANNEL_ITEMS, load_channel_items
from server import app


class KakaoWebhookDisabledTest(unittest.TestCase):
    def setUp(self):
        CHANNEL_ITEMS.clear()
        self.client = TestClient(app)

    def test_kakao_payload_is_rejected_and_not_stored(self):
        payload = {"userRequest": {"utterance": "성수 로쏘 가보기 https://example.com"}}
        res = self.client.post("/kakao-webhook", json=payload)
        self.assertEqual(res.status_code, 503)
        self.assertEqual(CHANNEL_ITEMS, [])

    def test_non_json_body_is_rejected_without_reading(self):
        res = self.client.post("/kakao-webhook", content=b"not json")
        self.assertEqual(res.status_code, 503)

    def test_load_channel_items_stays_empty(self):
        self.client.post("/kakao-webhook", json={"userRequest": {"utterance": "메모"}})
        result = load_channel_items()
        self.assertEqual(result["total_count"], 0)
        self.assertEqual(result["items"], [])


if __name__ == "__main__":
    unittest.main()
