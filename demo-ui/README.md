# demo-ui — 나챗방 서랍 비서 라이브 모바일 데모 클라이언트

Be My Agent 운영 엔드포인트(`nachaetbang-drawer-110edc.agent.be-myagent.ai/agent/v1/run`)를 실시간으로 호출하는 모바일 시연 UI입니다.
심사 기간 동결 대상(에이전트·프롬프트·MCP 서버·기획서)과 분리된 독립 클라이언트입니다.

## Vercel 배포 방법 (권장)

1. [Vercel](https://vercel.com/new)에서 `adamamaa/nachaetbang-drawer` 저장소를 Import 합니다.
2. **Project Settings**에서 아래 2가지만 설정합니다:
   - **Root Directory:** `demo-ui`
   - **Framework Preset:** `Other` (빌드 커맨드·출력 디렉터리 비워둠)
3. **Environment Variables**에 아래 키를 추가합니다:
   - `AGENTBUILDER_API_KEY`: Be My Agent 빌더 `[설정 → API 키]`에서 발급한 `x-api-key`
   - *(선택)* `AGENTBUILDER_ENDPOINT_URL`: 운영 엔드포인트 주소 변경 시에만 지정 (기본값 내장)
4. **Deploy** 클릭 후 배포 URL을 열면 상단에 `운영 엔드포인트 실시간 연동 준비 완료`가 표시됩니다.

> **참고:** `vercel.json`에 `api/run.js` `maxDuration: 300`(Fluid Compute Hobby 플랜 지원)이 설정되어 있어 40건 전체 정리(약 75~112초)도 타임아웃 없이 완료됩니다.

## 로컬 실행 방법 (Windows PowerShell)

```powershell
powershell -ExecutionPolicy Bypass -File .\demo-ui\start_demo.ps1
# 브라우저에서 http://localhost:8787/ 열기
```
