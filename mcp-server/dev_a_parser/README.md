# 개발 A 전담 폴더 (`dev_a_parser`)

## 담당 파일 (이 폴더 안에서만 수정하면 Git 충돌 없음!)
- `parser.py`: 카카오톡 나챗방 `.txt` 내보내기 파싱 (`parse_export`)
- `link_reader.py`: Treg API를 이용한 인스타 캡션·블로그 본문 추출 (`read_link`)

## 할 일 체크리스트 (12/6 마감)
- [ ] `treg.to` 가입 및 `TREG_TOKEN` 발급
- [ ] `link_reader.py`에서 `instagram.com` 링크는 Treg 인스타 전용 프로바이더(ScrapeCreators / AnyAPI 등)로 분기
- [ ] 실제 공개 인스타 3개 + 블로그 2개로 본문 추출 및 캐싱 테스트
- [ ] `parser.py`에 실제 아이폰·안드로이드·PC 카톡 내보내기 `.txt` 넣어 여러 줄 메시지·이모지 파싱 검증

## 로컬 테스트 예시
```bash
cd mcp-server
python -c "from dev_a_parser import parse_export; print(parse_export(use_sample=True)['total_count'])"
```
