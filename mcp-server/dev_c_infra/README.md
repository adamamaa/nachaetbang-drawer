# 개발 C 전담 폴더 (`dev_c_infra`) — 배포·운영 현황 (12/7 최신화)

## 1. 서버 구성
| 구분 | 용도 | MCP_API_KEY | 반영 방식 |
|---|---|---|---|
| **빌더 호스팅 MCP** (`nachaetbang-mcp-hosted`) | **심사용 메인** | 비워 둠 (빌더 내부 격리, `x-api-key` 미전송) | 새 버전 빌드 + 운영자 보안 검수 |
| **Render** (`nachaetbang-drawer-mcp`) | 개발·테스트·비상 백업 | 설정됨 (`x-api-key` 없으면 `/mcp` 401) | `main` 머지 시 자동 재배포 |

- 두 서버 모두 **루트 `Dockerfile`**(포트 8000)로 빌드합니다. `mcp-server/Dockerfile`은 사용하지 않습니다.
- Render 주소
  - 헬스체크: `https://nachaetbang-drawer-mcp.onrender.com/health` (`GET`/`HEAD` → `{"status":"ok",...}`)
  - MCP: `https://nachaetbang-drawer-mcp.onrender.com/mcp`
- 환경 변수: `MCP_API_KEY`, `KAKAO_REST_API_KEY`, `TREG_TOKEN`, `TREG_TOKEN_BACKUP`(선택) — 값은 저장소에 커밋하지 않습니다.

## 2. 심사 기간(12/11~12/21) 무중단 관리
- **UptimeRobot 키워드 모니터**가 5분마다 Render `/health`를 확인합니다.
  - 응답에 `"status":"ok"`가 없으면 알림을 보냅니다.
  - 무료 플랜이 15분 동안 요청이 없으면 잠드는 것도 막아 줍니다.
- 알림 메일은 개발 C 계정으로 받고, 메일 필터로 팀장님께 자동 전달되도록 설정했습니다. 실제 알림이 전달되는지는 아직 확인하지 못했습니다.
- `main` 머지는 곧 Render 즉시 재배포입니다.
  - 재배포하면 서버 메모리(판정 캐시 등)가 비워집니다.
  - 심사 기간에는 머지 전에 테스트 통과를 꼭 확인합니다.

## 3. 카카오 채널 웹훅 (`POST /kakao-webhook`) — 심사 기간 비활성화
- 지금은 요청 본문을 읽지 않고 **503**을 반환합니다. 오픈빌더 채널은 연결하지 않았습니다.
- `load_channel_items` 도구는 빌더 에이전트 연결을 유지하려고 남겨 두었고, **항상 빈 목록**을 반환합니다.
- 채널 기능은 기획서의 **향후 확장 로드맵** 항목입니다. 다시 열 때는 아래를 먼저 갖춰야 합니다.
  1. 오픈빌더 스킬 **헤더값 인증** (서버에서 검사, 불일치 시 401/403)
  2. 서버 메모리 대신 **외부 저장소** (Render 무료는 재시작 시 데이터가 사라짐)
  3. 카카오 `botUserKey`로 **사용자 구분** + 에이전트와 잇는 **1회용 연결 코드**
  4. 본문 크기·개수 제한, 보관 기간 자동 삭제, 개인정보 보관 안내
  5. 카카오 스킬 **5초 응답 제한** 대비 (저장 후 즉시 응답, 서버가 잠들지 않도록 유지)

## 4. 완료 내역
- [x] 유튜브 링크 제목·채널명(oEmbed) — PR #3
- [x] 지도 링크 분기 — PR #4
  - 네이버·카카오 지도 페이지는 열지 않고 종류만 안내
  - 구글은 주소의 `/maps/place/` 경로에서 장소명 추출
  - 단축 링크는 리다이렉트 헤더 1회만 확인
- [x] `requirements.txt` 의존성 버전 상한 고정 — PR #5
- [x] UptimeRobot 키워드 모니터 + 알림 메일 필터 설정
- [x] 웹훅 비활성화, `deploy_cloudrun.sh`(Cloud Run, 미사용) 삭제

## 5. 작업 규칙
- `main`에 직접 push하지 않고 브랜치 → PR로 올립니다.
- MCP 도구 설명(`server.py`)에는 **기능만** 씁니다.
  - "○○ 도구로 확인하세요" 같은 다른 도구 호출 지시는 빌더 보안 검사(AI Safe Evaluator)에서 **Tool Poisoning**으로 반려됩니다.
  - 도구 사용 순서 안내는 프롬프트(`agent-engineer/prompt_v4_smart.txt`)에 씁니다.
