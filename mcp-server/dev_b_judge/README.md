# 개발 B 전담 폴더 (`dev_b_judge`)

## 담당 파일 (이 폴더 안에서만 수정하면 Git 충돌 없음!)
- `judge.py`: 코드 기반 확정 3분류·날짜/요일 불일치 검증·점검표·SHA-256 해시 캐싱 (`judge_items`)
- `place_finder.py`: 카카오 로컬 API 장소 ID·주소·전화번호·카카오맵 링크 고정 (`find_place`)
- `calendar_maker.py`: 전날 오전 9시 알림(`.ics`) + 구글 캘린더 링크 생성 (`make_calendar`)

## 할 일 체크리스트 (12/6 마감)
- [ ] Kakao Developers 앱 생성 및 `KAKAO_REST_API_KEY` 발급
- [ ] `place_finder.py`로 샘플 가게 8곳 테스트 및 `place_id` 기준 중복 병합 보강
- [ ] `judge.py` 날짜·요일 엣지케이스 점검 (`12월 6일 토`, `12/24 아니면 25`, `월말`, `내년 3월` 등)
- [ ] `calendar_maker.py`가 만든 `.ics`를 실제 폰·구글 캘린더에서 열어 알림 시각(전날 오전 9시 KST) 검증

## 로컬 테스트 예시
```bash
cd mcp-server
python -c "from dev_b_judge import make_calendar; print(make_calendar([{'title':'테스트','date':'2026-12-25'}])['google_calendar_links'])"
```
