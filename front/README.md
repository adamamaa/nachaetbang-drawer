# front — 나챗방 서랍 비서 소개 영상 (Remotion)

`sample_nachaetbang.txt`를 실제 서버 코드(`mcp-server`)로 처리한 결과를 그대로 화면에 쓰는 소개 영상 프로젝트입니다.
심사 기간 동결 대상(에이전트·프롬프트·MCP 서버·기획서)과 무관한 로컬 작업물입니다.

## 실행

```bash
npm install
npm run dev                # 미리보기(Remotion Studio)
npx remotion render NachaetbangDrawer out/nachaetbang-drawer.mp4 --crf=17
node tools/stills.mjs s05  # 장면별 정지 화면 확인 (out/chk)
```

## 구성

| 위치 | 내용 |
| --- | --- |
| `src/data/real.json` | 샘플을 실제 서버 코드로 처리한 결과(파싱·판정·캘린더·도구 목록) |
| `src/data/vo.json` | 내레이션 문장과 문장별 시작 시각 |
| `src/scenes/` | 장면 13개 (S01 시작 ~ S13 마무리) |
| `src/timing.ts` | 장면 길이를 내레이션 길이에 맞춰 계산 |
| `public/vo/` | 내레이션 음성 (edge-tts, ko-KR-SunHiNeural 합성 음성) |
| `public/music/pad.mp3` | 배경음 (`tools/pad.py`로 직접 합성, 외부 음원 없음) |
| `public/fonts/` | Pretendard, JetBrains Mono (SIL OFL) |
| `tools/gen_vo.py` | 내레이션 다시 만들기 (문장을 고치면 재실행) |

## 화면에 쓴 수치의 근거

- 점검표·분류·일정 수치: `src/data/real.json` (기준일 2026-12-14, 메모 40건)
- 통계 3개(98.9% · 16% · 15.7일): 기획서 1번 항목의 출처 표기 그대로
- 반복 실행 15/15: `qa/reproducibility_test_log.md` (단독 순차 실행)
- 자동 테스트 33개: 단위 테스트 29개 + `dev_b_judge/test_dev_b.py` 검증 4개 (main `e48f86d` 기준 로컬 실행)

## 사용 조건 메모

- Remotion은 개인·비영리·직원 3명 이하 회사에 무료입니다(`node_modules/remotion/LICENSE.md`).
- 내레이션은 합성 음성입니다. 영상 마지막 화면에 표기했습니다.
