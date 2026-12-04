# 나챗방 서랍 비서 (`nachaetbang-drawer`)

> **2026 비 마이 에이전트(Be My Agent) 공모전** — B안 확정 개발 저장소  
> 카카오톡 '나와의 채팅'에 저장해 두고 잊은 장소·일정·링크를 놓치기 전에 **점검표, `.ics` 일정 파일(전날 오전 9시 알림), 카카오맵 링크**로 꺼내 주는 작업형 AI 에이전트

---

## 📁 폴더 구조

```text
.
├── docs/
│   └── 비마이에이전트_기획제안서_4차안_B안확정.pdf   # 최신 기획서 (B안 확정, 팀 공유용)
├── mcp-server/
│   ├── server.py                                     # FastMCP (Streamable HTTP) + FastAPI (/kakao-webhook, /health)
│   ├── requirements.txt                              # Python 의존성
│   └── Dockerfile                                    # Google Cloud Run 배포용
├── sample_nachaetbang.txt                            # 심사용 나챗방 40건 샘플 (기준일: 2026-12-14)
└── README.md
```

---

## 🔧 제공 MCP 도구 (`mcp-server/server.py`)

| 툴 / 엔드포인트 | 역할 | 담당 |
| :--- | :--- | :--- |
| `parse_export` | 카톡 나챗방 `.txt` 내보내기(아이폰·안드·PC·맥) 또는 내장 40건 샘플 파싱 | 개발 A |
| `read_link` | **Treg API**로 인스타 캡션·블로그 본문 추출 *(실패 시 안전 안내 폴백)* | 개발 A |
| `judge_items` | **코드 기반 확정 판정** (3분류·날짜/요일 불일치 검증·점검표·SHA-256 해시 캐싱) | 개발 B |
| `find_place` | **카카오 로컬 API**로 장소 ID·주소·전화번호·카카오맵 링크 고정 | 개발 B |
| `make_calendar` | 전날 오전 9시 알림(`VALARM`) `.ics` 및 구글 캘린더 추가 링크 생성 | 개발 B |
| `load_channel_items` + `POST /kakao-webhook` | 전용 1:1 카톡 채널(카카오 i 오픈빌더) 링크 수신·저장·조회 | 개발 C |
| `GET /health` | Cloud Run 상시 헬스체크 | 개발 C |

---

## 🚀 로컬 실행 및 Google Cloud Run 배포

### 1. 환경 변수 설정
```bash
MCP_API_KEY=원하는_임의의_시크릿키        # 빌더 외부 MCP 연결 시 x-api-key 헤더로 사용
KAKAO_REST_API_KEY=카카오_REST_API_키     # Kakao Developers 발급
TREG_TOKEN=treg_토큰                      # https://treg.to 발급
```

### 2. 로컬 테스트
```bash
cd mcp-server
pip install -r requirements.txt
uvicorn server:app --host 0.0.0.0 --port 8080 --reload
```

### 3. Google Cloud Run 서울 리전 배포 (심사 기간 슬립 방지 `--min-instances 1`)
```bash
# 주의: 배포 전 sample_nachaetbang.txt를 mcp-server/ 안에 복사해 두세요.
cp sample_nachaetbang.txt mcp-server/sample_nachaetbang.txt

gcloud run deploy nachaetbang-drawer-mcp \
  --source ./mcp-server \
  --region asia-northeast3 \
  --allow-unauthenticated \
  --min-instances 1 \
  --port 8080 \
  --set-env-vars "MCP_API_KEY=...,KAKAO_REST_API_KEY=...,TREG_TOKEN=..."
```

---

## 🔗 Be My Agent 빌더 연결 방법 (에이전트 담당)
1. `https://builder.be-myagent.ai` → 워크스페이스 **나챗방 부활** → **리소스 > MCP Server > MCP Server 생성**
2. **외부 MCP 연결** 선택 *(검수 없이 즉시 연결)*:
   - **MCP URL:** `https://<Cloud-Run-URL>/mcp`
   - **인증 헤더:** `x-api-key` = `<MCP_API_KEY>`
3. `나챗방 서랍 비서` (`nachaetbang-drawer`) 편집기에서 **`MCP 도구`** 카드를 추가해 `에이전트` 카드의 `도구` 포트에 연결 후 저장
4. **12/8(화)**까지 1차 릴리즈 생성 및 운영자 보안 검수 제출!
