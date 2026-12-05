#!/usr/bin/env bash
set -euo pipefail

# 사용 전 환경 변수를 채워 주세요:
# export MCP_API_KEY="임의의_시크릿키"
# export KAKAO_REST_API_KEY="카카오_REST_API_키"
# export TREG_TOKEN="treg_토큰"

gcloud run deploy nachaetbang-drawer-mcp \
  --source ../ \
  --region asia-northeast3 \
  --allow-unauthenticated \
  --min-instances 1 \
  --port 8080 \
  --set-env-vars "MCP_API_KEY=${MCP_API_KEY},KAKAO_REST_API_KEY=${KAKAO_REST_API_KEY},TREG_TOKEN=${TREG_TOKEN}"
