# 에이전트 엔지니어 전담 폴더 (`agent-engineer`)

## 담당 역할
Be My Agent 빌더(`builder.be-myagent.ai`)에서 **`나챗방 서랍 비서` (`nachaetbang-drawer`)**의 프롬프트 설계, 외부 MCP 서버 연결, 릴리즈 생성 및 운영 엔드포인트 배포를 총괄합니다.

## 주요 링크
- **빌더 편집기:** `https://builder.be-myagent.ai/agents/839c7e04-c021-4057-9ba1-c1344104a70f/editor`
- **빌더 Playground:** `https://builder.be-myagent.ai/agents/839c7e04-c021-4057-9ba1-c1344104a70f/playground`
- **공식 공급자 가이드:** `https://docs.be-myagent.ai/provider-guide`

## 폴더 내 파일
- `prompt_b_plan.md`: 빌더 `에이전트` 카드 `지시문`에 넣는 시스템 프롬프트 원문 (버전 관리용)

## 할 일 체크리스트 (12/5 ~ 12/8 핵심 마감)
- [ ] **12/5~12/6 (사전 준비):** `prompt_b_plan.md` 검토 및 실제 카톡 `.txt` 업로드 시 출력 포맷 미세 튜닝
- [ ] **12/6 밤 (외부 MCP 연결):** 개발 C에게 받은 Cloud Run 주소로 빌더 **`리소스 > MCP Server > 외부 MCP 연결`** 등록 *(검수 없이 즉시 연결)*
  - **MCP URL:** `https://<Cloud-Run-URL>/mcp`
  - **인증 헤더:** `x-api-key` = `<MCP_API_KEY>`
- [ ] **12/6 밤 (캔버스 연결):** `나챗방 서랍 비서` 편집기에 **`MCP 도구`** 카드 추가 → `에이전트` 카드의 `도구` 포트에 연결 → **AI가 직접 계산하지 않고 반드시 MCP 툴(`parse_export`, `judge_items`, `find_place`, `read_link`, `make_calendar`)을 호출하도록** `지시문` 업데이트 후 저장
- [ ] **12/7 (QA 피드백 반영):** QA의 10회 반복 테스트에서 1회라도 어긋나면 프롬프트/툴 호출 지시 수정 → **10/10 재현성 확보**
- [ ] **12/8(화) (최우선 마일스톤!):** 빌더에서 **1차 릴리즈 생성 → 운영자 보안 검수 제출** → 승인 후 배포 및 운영 엔드포인트 URL 확보
- [ ] **12/9~12/10:** 운영 엔드포인트 URL에서 최종 실측 결과 확인 및 기획·영상팀에 공유
