"""개발 B 전담 모듈 자동 검증 테스트 (실행: cd mcp-server && python dev_b_judge/test_dev_b.py)"""
import asyncio
from datetime import date
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dev_b_judge.calendar_maker import make_calendar
from dev_b_judge.judge import _parse_deterministic_date, judge_items
from dev_b_judge.place_finder import find_place


def test_date_edge_cases():
    base = date(2026, 12, 14)

    # 1) Weekday mismatch: 2026-12-06 is Sunday, not Saturday
    dt, reason = _parse_deterministic_date("12월 6일 토", base)
    assert dt is None and "불일치" in (reason or ""), f"요일 불일치 실패: {dt}, {reason}"

    # 2) Valid weekday: 2026-12-25 is Friday
    dt, reason = _parse_deterministic_date("12/25(금)", base)
    assert dt == date(2026, 12, 25) and reason is None, f"정상 요일 실패: {dt}, {reason}"

    # 3) Multiple candidate dates
    dt, reason = _parse_deterministic_date("12/24 아니면 25", base)
    assert dt is None and "후보 날짜" in (reason or ""), f"후보 날짜 실패: {dt}, {reason}"

    # 4) Ambiguous expressions (must NOT misread '월' as Monday!)
    for expr in ["월말까지", "내년 3월", "다음 주쯤"]:
        dt, reason = _parse_deterministic_date(expr, base)
        assert dt is None and reason is not None, f"애매한 날짜 실패({expr}): {dt}, {reason}"

    # 5) Explicit next-year date
    dt, reason = _parse_deterministic_date("2027/1/11", base)
    assert dt == date(2027, 1, 11) and reason is None, f"연도 지정 날짜 실패: {dt}, {reason}"

    # 6) Yearless next-year date saved in December (e.g. "1/10" -> 2027-01-10, Sunday)
    dt, reason = _parse_deterministic_date("1/10(일)", base, saved_dt=date(2026, 12, 6))
    assert dt == date(2027, 1, 10) and reason is None, f"연도 생략 내년 날짜 보정 실패: {dt}, {reason}"

    # 7) Recent past date within 60 days stays in current year (e.g. saved 12/10, "12/5")
    dt, reason = _parse_deterministic_date("12/5", base, saved_dt=date(2026, 12, 10))
    assert dt == date(2026, 12, 5) and reason is None, f"최근 지난 날짜 유지 실패: {dt}, {reason}"

    # 8) Dot and hyphen M.D / M-D formats & Korean YYYY년 M월 D일
    assert _parse_deterministic_date("12.24", base) == (date(2026, 12, 24), None)
    assert _parse_deterministic_date("12-24", base) == (date(2026, 12, 24), None)
    assert _parse_deterministic_date("2025년 12월 1일", base) == (date(2025, 12, 1), None)

    # 9) Words starting with weekday chars ("월세", "화이트", "일정") must NOT trigger weekday mismatch
    assert _parse_deterministic_date("12/20 월세", base) == (date(2026, 12, 20), None)
    assert _parse_deterministic_date("12/25 화이트", base) == (date(2026, 12, 25), None)
    assert _parse_deterministic_date("12월 22일 일정", base) == (date(2026, 12, 22), None)

    print("[PASS] test_date_edge_cases")


def test_judge_and_dedup():
    sample_items = [
        {"id": 1, "saved_on": "2026-10-12", "text": "런던베이글뮤지엄 안국", "place_name": "런던베이글뮤지엄 안국", "place_id": "111"},
        {"id": 2, "saved_on": "2026-10-19", "text": "을지로 만선호프", "place_name": "을지로 만선호프", "place_id": "222"},
        {"id": 3, "saved_on": "2026-12-02", "text": "성수 어니언", "place_name": "어니언 성수", "place_id": "333"},
        {"id": 4, "saved_on": "2026-12-10", "text": "어니언 성수 또 가기", "place_name": "성수 어니언 카페", "place_id": "333"},
        {"id": 5, "saved_on": "2026-12-09", "text": "성수 빈티지 팝업 12/18까지", "date_expr": "12/18"},
        {"id": 6, "saved_on": "2026-12-09", "text": "청년 월세 지원금 12/20", "date_expr": "12/20"},
        {"id": 7, "saved_on": "2026-10-12", "text": "서울국제도서전 10/18", "date_expr": "10/18"},
        {"id": 8, "saved_on": "2026-12-02", "text": "12월 6일 토 결혼식", "date_expr": "12월 6일 토"},
        {"id": 9, "saved_on": "2026-12-05", "text": "홈파티 12/24 아니면 25", "date_expr": "12/24 아니면 25"},
        {"id": 10, "saved_on": "2026-11-04", "text": "https://www.instagram.com/p/test/"},
    ]

    r1 = judge_items("2026-12-14", sample_items, file_hash="test-hash-1")
    r2 = judge_items("2026-12-14", sample_items, file_hash="test-hash-1")
    r_partial = judge_items("2026-12-14", sample_items[:3], file_hash="test-hash-1")
    r_full_again = judge_items("2026-12-14", sample_items, file_hash="test-hash-1")
    assert r1 == r2 == r_full_again, "해시 캐싱 재현성 불일치"
    assert r_partial["summary"]["total"] == 3 and r_full_again["summary"]["total"] == 10, "부분/전체 캐시 충돌"
    assert r1["summary"]["places_count"] == 3, f"place_id 중복 병합 실패: {r1['summary']}"
    assert r1["summary"]["urgent_7days_count"] == 2, f"7일 이내 마감 실패: {r1['summary']}"
    assert r1["summary"]["past_count"] == 1, f"지난 일정 실패: {r1['summary']}"
    assert r1["summary"]["needs_check_count"] == 3, f"확인 필요 실패: {r1['needs_check']}"
    assert r1["revisit_saturday"] == "2026-12-19", f"다시 보기 토요일 실패: {r1['revisit_saturday']}"

    # Tolerates non-ISO saved_on ("2026.12.14") and isolates bad saved_on without crashing
    res_tolerant = judge_items(
        "2026.12.14",
        [
            {"id": 1, "saved_on": "2026.12.09", "text": "12.18 팝업", "date_expr": "12.18"},
            {"id": 2, "saved_on": "알수없음", "text": "깨진 저장일 메모", "place_name": "어딘가"},
        ],
    )
    assert res_tolerant["summary"]["urgent_7days_count"] == 1
    assert res_tolerant["summary"]["needs_check_count"] == 1

    # QA-03: filler-only link memos go to needs_check, while titled link ("쿠팡 무선 이어폰 케이스") stays normal other
    res_qa03 = judge_items(
        "2026-12-08",
        [
            {"id": 1, "saved_on": "2026-12-08", "text": "이거 나중에 확인해야겠다 https://test-a.invalid/837291"},
            {"id": 2, "saved_on": "2026-12-08", "text": "여기도 저장해두자 https://test-b.invalid/927145"},
            {"id": 3, "saved_on": "2026-12-08", "text": "이것도 잊지 말고 확인하기 https://test-c.invalid/628391"},
            {"id": 4, "saved_on": "2026-12-08", "text": "쿠팡 무선 이어폰 케이스 https://www.coupang.com/vp/products/123456"},
        ],
    )
    assert res_qa03["summary"]["others_count"] == 4
    assert res_qa03["summary"]["needs_check_count"] == 3, f"QA-03 확인 필요 분류 실패: {res_qa03['needs_check']}"

    print("[PASS] test_judge_and_dedup")


def test_calendar_determinism():
    events = [
        {"title": "성수 연말 빈티지 팝업", "date": "2026-12-18"},
        {"title": "다시 보기: 런던베이글뮤지엄 안국, 성수 어니언 카페", "date": "2026-12-19", "start_time": "11:00"},
        {"title": "12/20 회식\n강남역 7시; 회비지참", "date": "2026.12.20", "start_time": "오후 7시 30분"},
    ]
    runs = [make_calendar(events)["ics_content"] for _ in range(5)]
    assert len(set(runs)) == 1, "5회 .ics 바이트 동일성 실패"
    assert "TRIGGER;VALUE=DATE-TIME:20261217T000000Z" in runs[0], "전날 오전 9시 KST(00:00Z) 알림 누락"
    assert "SUMMARY:12/20 회식\\n강남역 7시\\; 회비지참\r\n" in runs[0], "RFC 5545 줄바꿈/특수문자 이스케이프 실패"
    assert "SUMMARY:다시 보기: 런던베이글뮤지엄 안국\\, 성수 어니언 카페\r\n" in runs[0], "RFC 5545 쉼표 이스케이프 실패"
    assert "ctz=Asia/Seoul" in make_calendar(events)["google_calendar_links"][0]["google_calendar_url"]

    print("[PASS] test_calendar_determinism (5회 바이트 동일 및 RFC 5545 이스케이프 확인)")


async def test_place_finder():
    res = await find_place("런던베이글뮤지엄 안국")
    assert "kakao_map_url" in res
    mode = "실제 카카오 API" if res.get("found") else "키 미설정 폴백"
    print(f"[PASS] test_place_finder ({mode}): {res['kakao_map_url']}")


if __name__ == "__main__":
    test_date_edge_cases()
    test_judge_and_dedup()
    test_calendar_determinism()
    asyncio.run(test_place_finder())
    print("\nALL DEV B TESTS PASSED!")
