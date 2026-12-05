# 개발 A 전담 폴더 (`dev_a_parser`)

## 담당 파일 (이 폴더 안에서만 수정하면 Git 충돌 없음!)
- `parser.py`: 카카오톡 나챗방 `.txt` 및 Mac `Date,User,Message` CSV 내보내기 파싱 (`parse_export`)
- `link_reader.py`: Treg API를 이용한 인스타 캡션·블로그 본문 추출 (`read_link`)

## 할 일 체크리스트 (12/6 마감)
- [x] `treg.to` 가입 및 로컬 검증용 `TREG_TOKEN` 발급
- [x] `link_reader.py`에서 인스타 게시물·릴스 링크는 Treg의 ScrapeCreators로, 일반 블로그·웹 링크는 Crawl4AI로 분기
- [x] 실제 공개 인스타 3개 + 블로그 2개로 본문 추출 및 캐싱 테스트
- [ ] 실제 아이폰·안드로이드·PC·맥 카톡 내보내기 파일로 여러 줄 메시지·이모지 파싱 검증

## 로컬 테스트 예시
```bash
cd mcp-server
python -c "from dev_a_parser import parse_export; print(parse_export(use_sample=True)['total_count'])"
python -m unittest dev_a_parser.test_parser dev_a_parser.test_link_reader
```

파싱 테스트는 팀 샘플과 테스트용 PC·모바일·Mac 메시지에서 날짜, 줄바꿈, 이모지, URL을 확인합니다. `사진`, `사진 3장`, `이모티콘`처럼 미디어 표시만 있는 줄을 제외합니다. 링크 읽기 테스트는 모의 응답으로 요청 형식, 본문 추출, 캐시 만료 및 실패 처리를 확인합니다. 성공한 본문은 최대 1,500자로 반환하며, 같은 링크는 최대 1시간 동안 서버 메모리에서 재사용합니다. 실제 공개 링크 검증은 팀에서 발급한 `TREG_TOKEN`을 실행 환경에 설정한 뒤 진행합니다.

## 실제 입력 검증

아래 명령은 공개 인스타 게시물 3건과 블로그 글 2건에서 본문과 캐시 재사용을 확인합니다. Treg 실호출이 발생합니다. 현재 실행 환경에 토큰이 없다면 화면에 가려지는 입력란에서 받습니다. 결과는 링크 번호, 본문 길이, 캐시 확인 여부만 표시합니다.

```powershell
python -m dev_a_parser.verify_live --links "https://www.instagram.com/reel/DdRyQxKteC1/" "https://www.instagram.com/reel/Dd1gQBsCWE8/" "https://www.instagram.com/barstoolsports/p/DH3tWudxIKB/" "https://blog.python.org/2024/10/python-3130-final-released.html" "https://blog.cloudflare.com/birthday-week-2025-wrap-up/"
```

기기별로 새 테스트 대화에 아래 **두 줄을 하나의 메시지로** 보내고, 내보낸 파일을 준비합니다. Mac에서 `.csv`가 생성되면 그 파일을 사용합니다.

```text
개발 A 확인 🎉
https://example.com/dev-a-check
```

`mcp-server`에서 다음 명령으로 줄바꿈, 이모지, URL이 한 메시지에 들어 있는지 확인합니다. 실제 파일 경로를 넣고, 기기 하나씩 시험하려면 해당 옵션만 사용하면 됩니다. 이 검증은 로컬에서 실행하며 대화 원문을 출력하거나 외부에 전송하지 않습니다.

```powershell
python -m dev_a_parser.verify_live --iphone "iphone.txt" --android "android.txt" --pc "pc.txt" --mac "mac.csv"
```
