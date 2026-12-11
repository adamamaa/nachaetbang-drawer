import React from "react";
import { useCurrentFrame } from "remotion";
import {
  Card,
  Chip,
  Counter,
  Heading,
  IconCheck,
  pop,
  prog,
  Rise,
  Shell,
} from "../components";
import { C, MONO } from "../theme";
import { at } from "../timing";

/** qa/reproducibility_test_log.md: 단독 순차 실행 15/15 */
const RUNS = { sample: 10, txt: 5 };
/** 2026-12-11 main 기준 로컬 실행: 단위 테스트 29 + 판정 검증 4 */
const TESTS = { unit: 29, judge: 4 };

export const S11Trust: React.FC = () => {
  const frame = useCurrentFrame();
  const tFlow = at(3.8);
  const tRuns = at(6.8);
  const tTests = at(11.7);
  const total = RUNS.sample + RUNS.txt;
  const done = Math.floor(prog(frame, tRuns, 80) * total + 0.001);

  return (
    <Shell id="s11" chapter="09 · 재현성" accent={C.mint}>
      <Heading
        step="REPRODUCIBILITY"
        accent={C.mint}
        title={
          <>
            같은 입력, <span style={{ color: C.mint }}>같은 결과</span>
          </>
        }
      />
      <div
        style={{
          position: "absolute",
          left: 110,
          right: 110,
          top: 330,
          display: "flex",
          alignItems: "center",
          gap: 18,
        }}
      >
        {[
          { label: "AI · 표현 찾기", c: C.yellow },
          { label: "코드 · 날짜 계산 · 분류 · 점검표", c: C.mint },
          { label: "매번 같은 결과", c: C.text },
        ].map((k, i) => (
          <React.Fragment key={k.label}>
            {i > 0 ? (
              <div
                style={{
                  fontSize: 36,
                  color: C.dim,
                  opacity: prog(frame, tFlow + i * 12, 10),
                }}
              >
                →
              </div>
            ) : null}
            <Rise at={tFlow + i * 12} y={18}>
              <Chip color={k.c} size={30}>
                {k.label}
              </Chip>
            </Rise>
          </React.Fragment>
        ))}
      </div>

      <Rise
        at={tRuns - 14}
        y={40}
        style={{ position: "absolute", left: 110, top: 436, width: 900, height: 440 }}
      >
        <Card accent={C.mint} style={{ height: "100%", padding: "32px 40px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 40 }}>
            <div>
              <div style={{ fontSize: 30, fontWeight: 700, color: C.mute }}>
                반복 실행 · 정답표 일치
              </div>
              <div
                style={{
                  fontSize: 150,
                  fontWeight: 800,
                  letterSpacing: -6,
                  color: C.mint,
                  lineHeight: 1.1,
                  fontVariantNumeric: "tabular-nums",
                }}
              >
                {done}
                <span style={{ color: C.dim, fontSize: 100 }}> / {total}</span>
              </div>
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 14, width: 350 }}>
              {Array.from({ length: total }).map((_, i) => {
                const on = i < done;
                const p = pop(frame, tRuns + (i / total) * 80, 12);
                return (
                  <div
                    key={i}
                    style={{
                      width: 56,
                      height: 56,
                      borderRadius: 18,
                      border: `2px solid ${on ? C.mint : C.line}`,
                      backgroundColor: on ? `${C.mint}22` : "transparent",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                    }}
                  >
                    <div style={{ transform: `scale(${on ? p : 0})`, display: "flex" }}>
                      <IconCheck size={32} color={C.mint} />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
          <div style={{ marginTop: 22, display: "flex", gap: 14 }}>
            <Chip color={C.text} size={24}>
              샘플로 해보기 {RUNS.sample}/{RUNS.sample}
            </Chip>
            <Chip color={C.text} size={24}>
              TXT 첨부 {RUNS.txt}/{RUNS.txt}
            </Chip>
          </div>
          <div style={{ marginTop: 16, fontSize: 21, color: C.dim }}>
            빌더 Playground 단독 순차 실행 기준 · qa/reproducibility_test_log.md
          </div>
        </Card>
      </Rise>

      <Rise
        at={tTests}
        y={40}
        style={{ position: "absolute", left: 1050, top: 436, width: 760, height: 440 }}
      >
        <Card accent={C.blue} style={{ height: "100%", padding: "32px 40px" }}>
          <div style={{ fontSize: 30, fontWeight: 700, color: C.mute }}>
            자동 테스트 통과
          </div>
          <div
            style={{
              fontSize: 150,
              fontWeight: 800,
              letterSpacing: -6,
              color: C.blue,
              lineHeight: 1.1,
              fontVariantNumeric: "tabular-nums",
            }}
          >
            <Counter to={TESTS.unit + TESTS.judge} at={tTests + 6} dur={30} />
            <span style={{ fontSize: 60, letterSpacing: -2 }}> 개</span>
          </div>
          {[
            { label: "단위 테스트 (파서 · 링크 · 웹훅)", n: TESTS.unit },
            { label: "판정 검증 (날짜 · 분류 · 캘린더 · 장소)", n: TESTS.judge },
          ].map((r, i) => (
            <div
              key={r.label}
              style={{
                marginTop: 16,
                display: "flex",
                alignItems: "center",
                gap: 14,
                fontSize: 28,
                fontWeight: 600,
                opacity: prog(frame, tTests + 24 + i * 10, 12),
              }}
            >
              <IconCheck size={30} color={C.blue} />
              <div style={{ flex: 1 }}>{r.label}</div>
              <div style={{ fontFamily: MONO, fontWeight: 700, color: C.blue }}>
                {r.n}
              </div>
            </div>
          ))}
        </Card>
      </Rise>
    </Shell>
  );
};
