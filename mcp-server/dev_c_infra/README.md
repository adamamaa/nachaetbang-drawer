# 개발 C 전담 폴더 (`dev_c_infra`)

## 담당 파일 (이 폴더 + `server.py`·`Dockerfile` 배포 관리)
- `webhook.py`: 전용 1:1 카톡 채널 오픈빌더 웹훅 (`/kakao-webhook`) 및 저장 조회 (`load_channel_items`)
- `deploy_cloudrun.sh`: Google Cloud Run 서울 리전(`asia-northeast3`, `--min-instances 1`) 배포 스크립트

## 할 일 체크리스트 (12/6 배포 마감)
- [ ] 개발 A(`dev_a_parser`)·개발 B(`dev_b_judge`) PR 머지 후 통합 실행 테스트
- [ ] Google Cloud Run 서울 리전 배포 (`MCP_API_KEY`, `KAKAO_REST_API_KEY`, `TREG_TOKEN` 설정)
- [ ] 배포된 주소(`https://<url>/mcp`)와 `x-api-key`를 에이전트 담당에게 전달
- [ ] *(코어 배포 후)* 개인 카톡 채널·오픈빌더 개설 및 `https://<url>/kakao-webhook` 연결
- [ ] **12/11~12/21 심사 기간 무중단 유지** (`/health` 모니터링)
