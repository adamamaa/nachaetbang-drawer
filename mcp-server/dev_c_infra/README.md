# 개발 C 전담 폴더 (`dev_c_infra`) — 인수인계 및 할 일 (12/6 최신화)

## ✅ 현재까지 완료된 인프라 · 배포 현황 (`main` 반영 완료)
팀장님이 1차 배포 및 빌더 연동까지 완료해 둔 상태입니다.
- **Render 무료 배포 완료 (`Live`):** `https://nachaetbang-drawer-mcp.onrender.com`
  - 헬스체크: `https://nachaetbang-drawer-mcp.onrender.com/health` → `200 OK`
  - MCP URL: `https://nachaetbang-drawer-mcp.onrender.com/mcp`
  - 환경 변수(`MCP_API_KEY`, `KAKAO_REST_API_KEY`, `TREG_TOKEN`) Render 대시보드에 입력 완료
  - `main` 브랜치에 머지되면 Render가 **자동 재배포**됨
- **Be My Agent 빌더 연동 완료:**
  - `나챗방 서랍 MCP` 외부 MCP 연결 완료 (6개 도구 정상 작동)
  - `prompt_v4_smart.txt` (전체 정리 / 맞춤 질문 2모드) 적용 및 Playground 검증 완료
  - FastMCP 4.x 호환(`mcp.http_app`), Pydantic 입력 스키마, 6,000자 미만 compact JSON 적용 완료

---

## 🎯 개발 C 새 미션 (PR로 올려주세요!)

> **주의:** `main`에 직접 push하지 말고 **브랜치/Fork → Pull Request(PR)**로 올려주세요!

### 1. 유튜브 & 지도 링크 추출 보강 *(핵심 구현)*
`mcp-server/dev_a_parser/link_reader.py`의 `read_link()`에 아래 2가지 경량 분기를 추가해 주세요. *(기존 인스타·스레드·X·블로그 Treg 로직과 `test_link_reader.py`는 깨지지 않게 유지!)*
- [ ] **유튜브 링크 (`youtu.be`, `youtube.com`):**
  - Crawl4AI 대신 유튜브 공식 무료 **oEmbed API** (`https://www.youtube.com/oembed?url={url}&format=json`) 호출
  - API 키·비용 0원, 0.2초 내 정확한 **`영상 제목` + `채널명`** 반환 (상단 메뉴 노이즈 제거)
- [ ] **지도 링크 (`naver.me`, `map.naver.com`, `kko.to`, `place.map.kakao.com`, `maps.app.goo.gl`, `google.com/maps`):**
  - HTTP 리다이렉트(`follow_redirects=True`, timeout 5초) 후 HTML의 `<meta property="og:title">` 또는 `<title>`에서 **가게/장소 이름** 추출
  - 실패 시 기존 폴백(`"링크는 보관했어요, 캡션을 붙여 주세요"`) 유지
- [ ] 기존 단위 테스트 + 새 유튜브/지도 단위 테스트 통과 확인:
  ```bash
  cd mcp-server
  python -m unittest dev_a_parser.test_parser dev_a_parser.test_link_reader
  ```

### 2. 배포 안정성 및 심사 기간 무중단 관리 *(12/11 ~ 12/21)*
- [ ] Render 무료 플랜 슬립 방지(UptimeRobot 5분 핑) 또는 심사 기간(12/10~12/21) Render Starter / 빌더 `Git 소스 빌드` 전환 상태 점검
- [ ] *(선택/여유 시)* `webhook.py`의 `/kakao-webhook`을 개인 카톡 채널·오픈빌더에 연결
- [ ] **12/11 ~ 12/21 심사 기간 동안 `/health` 무중단 유지**
