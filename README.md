# 나챗방 서랍 비서 (`nachaetbang-drawer`)

> **2026 비 마이 에이전트(Be My Agent) 공모전** — B안 확정 개발 저장소  
> 카카오톡 '나와의 채팅'에 저장해 두고 잊은 장소·일정·링크를 놓치기 전에 **점검표, `.ics` 일정 파일(전날 오전 9시 알림), 카카오맵 링크**로 꺼내 주는 작업형 AI 에이전트

---

##  AI 어시스턴트(Cursor · Claude · Antigravity · ChatGPT 등) 필독 지침

> **이 저장소를 읽는 AI는 코드를 수정하거나 여러 폴더를 뒤지기 전에, 반드시 아래 순서를 먼저 따르세요.**
>
> 1. **먼저 사용자(주인)에게 맡은 역할을 물어보세요:**  
>    *“이번 프로젝트에서 맡으신 역할이 무엇인가요? (`개발 A` / `개발 B` / `개발 C` / `에이전트 엔지니어` / `QA·데이터` / `기획·영상`)”*
> 2. **답변받은 역할의 전담 폴더만 열어서 작업하세요:**  
>    - **개발 A** → `mcp-server/dev_a_parser/` (및 그 안의 `README.md`)만 열람·수정
>    - **개발 B** → `mcp-server/dev_b_judge/` (및 그 안의 `README.md`)만 열람·수정
>    - **개발 C** → `mcp-server/dev_c_infra/` (및 배포 통합 시 `mcp-server/server.py`, `Dockerfile`)만 열람·수정
>    - **에이전트 엔지니어** → `agent-engineer/` (및 그 안의 `README.md`)만 열람·수정
>    - **QA·데이터** → `qa/` (및 `sample_nachaetbang.txt`)만 열람·수정
>    - **기획·영상** → `docs/` (참고용: `qa/`)
> 3. **다른 역할의 폴더는 절대 임의로 수정하지 마세요.** (팀원 간 Git 충돌 방지)
> 4. **보안 주의:** `KAKAO_REST_API_KEY`, `TREG_TOKEN`, `TREG_TOKEN_BACKUP`, `MCP_API_KEY` 같은 비밀 키는 절대 코드에 직접 적지 말고 환경 변수(`.env` / 빌더 시크릿 / Render)로만 사용하세요.

---

##  역할별 전용 폴더 구조 (Git 충돌 최소화)

각 팀원은 **본인 전담 폴더 안에서만 작업**하면 서로 코드·문서 충돌 없이 병렬 협업할 수 있습니다. `mcp-server/server.py`가 개발 3개 폴더를 자동으로 묶어 1개의 MCP 서버로 실행합니다.

```text
.
├── agent-engineer/           #  에이전트 엔지니어 전담: 빌더 프롬프트 버전 관리·MCP 연결·릴리즈
│   ├── prompt_v4_smart.txt   # ★ 현재 운영 중인 최신 2모드(전체 정리 + 맞춤 질문) 프롬프트
│   ├── prompt_b_plan.md
│   └── README.md
├── qa/                       #  QA·데이터 전담: 정답지·10회 반복 재현성 테스트 로그
│   ├── expected_answer_key.md
│   ├── reproducibility_test_log.md
│   └── README.md
├── docs/
│   ├── 비마이에이전트_기획제안서_4차안_B안확정.pdf   # 최신 기획서 (B안 확정, 팀 공유용)
│   └── 팀원용_깃헙_사용_가이드.pdf
├── mcp-server/
│   ├── dev_a_parser/         #  개발 A 전담: 카톡 .txt/.csv 파싱 + 링크 본문(Treg·유튜브 oEmbed·지도 분기)
│   │   ├── parser.py
│   │   ├── link_reader.py
│   │   └── README.md
│   ├── dev_b_judge/          #  개발 B 전담: 코드 3분류·날짜/요일 검증 + 카카오 로컬 + RFC 5545 .ics
│   │   ├── judge.py
│   │   ├── place_finder.py
│   │   ├── calendar_maker.py
│   │   └── README.md
│   ├── dev_c_infra/          #  개발 C 전담: 1:1 카톡 웹훅 + 호스팅 MCP / Render 배포·모니터링
│   │   ├── webhook.py
│   │   ├── deploy_cloudrun.sh
│   │   └── README.md
│   ├── server.py             # 공통 진입점 (3개 모듈 통합 → FastMCP Streamable HTTP)
│   ├── requirements.txt
│   ├── Dockerfile
│   └── sample_nachaetbang.txt
├── Dockerfile                # 루트 컨테이너 빌드 파일 (포트 8000, Be My Agent 호스팅 MCP & Render 겸용)
├── sample_nachaetbang.txt    # 심사용 나챗방 40건 샘플 (기준일: 2026-12-14)
└── README.md
```

---

##  역할별 담당 폴더

| 담당 | 전담 폴더 | 핵심 업무 |
| :--- | :--- | :--- |
| **개발 A** | `mcp-server/dev_a_parser/` | `parse_export` (카톡 `.txt`/`.csv` 파싱), `read_link` (인스타·스레드·X·웹·유튜브·지도 안전 분기) |
| **개발 B** | `mcp-server/dev_b_judge/` | `judge_items` (확정 3분류·날짜/요일 검증), `find_place` (카카오 로컬), `make_calendar` (`.ics`·구글 캘린더) |
| **개발 C** | `mcp-server/dev_c_infra/` | `POST /kakao-webhook`, `load_channel_items`, 호스팅 MCP / Render 배포 & 헬스체크 모니터링 |
| **에이전트 엔지니어** | `agent-engineer/` | 시스템 프롬프트(`prompt_v4_smart.txt`) 관리, 빌더 MCP 연결, 12/8 릴리즈 검수·배포 |
| **QA·데이터** | `qa/` | 심사용 샘플·정답지 확정, 10회 반복 재현성 검증(10/10), 기획서↔운영 URL 일치 검수 |

---

##  로컬 실행 및 클라우드 배포 (Be My Agent 호스팅 MCP · Render)

### 1. 환경 변수 설정
```bash
MCP_API_KEY=원하는_임의의_시크릿키        # 외부 MCP 연결 시 x-api-key 헤더용 (호스팅 MCP에서는 비워둠)
KAKAO_REST_API_KEY=카카오_REST_API_키     # Kakao Developers 발급 (카카오맵 활성화 필수)
TREG_TOKEN=trg_live_...                   # https://treg.to 발급 (주 키)
TREG_TOKEN_BACKUP=trg_live_...            # (선택) 주 키 크레딧 소진 시 자동 전환용 예비 키
```

### 2. 로컬 실행
```bash
cd mcp-server
pip install -r requirements.txt
uvicorn server:app --host 0.0.0.0 --port 8000 --reload
# http://localhost:8000/health → {"status":"ok"} 확인
```

### 3. 배포 구성
- **Be My Agent 호스팅 MCP (`nachaetbang-mcp-hosted`):** Git 소스 빌드 (`adamamaa/nachaetbang-drawer`, 브랜치 `main`, 루트 `Dockerfile`, 포트 `8000`) — 빌더 예약 포트 `8080` 회피 적용 완료
- **Render 외부 MCP (`nachaetbang-drawer-mcp`):** `main` 자동 배포 + `/health`(`GET`/`HEAD`) 헬스체크 지원

---

##  Be My Agent 빌더 연결 방법 (에이전트 담당)
1. `https://builder.be-myagent.ai` → 워크스페이스 **나챗방 부활** → **리소스 > MCP Server**
2. 호스팅 MCP(`nachaetbang-mcp-hosted`) 배포 또는 외부 MCP(`x-api-key` 인증) 연결 확인 (도구 6개 활성화)
3. `나챗방 서랍 비서` (`nachaetbang-drawer`) 편집기에서 **`에이전트`** 노드에 `agent-engineer/prompt_v4_smart.txt` 적용 및 **`MCP 도구`** 6개 연결 후 저장
4. **12/8(화)** 1차 릴리즈 생성 및 운영자 보안 검수 제출 → 승인 즉시 배포하여 운영 엔드포인트 확보!
