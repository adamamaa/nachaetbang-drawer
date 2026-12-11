import React from "react";
import { useCurrentFrame } from "remotion";
import { Chip, IconCheck, prog, Rise, Shell } from "../components";
import { C } from "../theme";
import { at } from "../timing";

const TEXT = "샘플로 해보기";

export const S13Outro: React.FC = () => {
  const frame = useCurrentFrame();
  const typed = Math.round(prog(frame, at(0.15), 34) * TEXT.length);
  const caret = Math.floor(frame / 12) % 2 === 0;
  const tEnd = at(6.6);
  const out = prog(frame, tEnd - 6, 16);

  return (
    <Shell id="s13" chapter="Lets Glow" accent={C.yellow}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          top: 100,
          bottom: 150,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          opacity: 1 - out,
          transform: `translateY(${-out * 30}px)`,
        }}
      >
        <Rise at={6} y={30}>
          <div
            style={{
              width: 1100,
              height: 150,
              borderRadius: 40,
              backgroundColor: C.card,
              border: `2px solid ${C.yellow}99`,
              boxShadow: `0 30px 90px ${C.yellow}22`,
              display: "flex",
              alignItems: "center",
              padding: "0 54px",
              fontSize: 76,
              fontWeight: 800,
              letterSpacing: -2.5,
            }}
          >
            <span>{TEXT.slice(0, typed)}</span>
            <span
              style={{
                width: 5,
                height: 80,
                marginLeft: 8,
                backgroundColor: C.yellow,
                opacity: caret ? 1 : 0,
              }}
            />
            <div
              style={{
                marginLeft: "auto",
                width: 92,
                height: 92,
                borderRadius: 30,
                backgroundColor: C.yellow,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                transform: `scale(${0.9 + 0.1 * prog(frame, at(1.5), 10)})`,
              }}
            >
              <svg width={46} height={46} viewBox="0 0 24 24" fill="none" stroke={C.bg} strokeWidth={2.6} strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 19V5M5.5 11.5L12 5l6.5 6.5" />
              </svg>
            </div>
          </div>
        </Rise>
        <div style={{ display: "flex", gap: 24, marginTop: 60 }}>
          <Rise at={at(3.45)} y={24}>
            <Chip color={C.mint} size={44}>
              <IconCheck size={44} color={C.mint} /> 로그인 없이
            </Chip>
          </Rise>
          <Rise at={at(4.7)} y={24}>
            <Chip color={C.blue} size={44}>
              <IconCheck size={44} color={C.blue} /> 한 번의 응답으로
            </Chip>
          </Rise>
        </div>
      </div>

      <div
        style={{
          position: "absolute",
          inset: 0,
          top: 100,
          bottom: 150,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <Rise at={tEnd} y={40} dur={24}>
          <div style={{ fontSize: 160, fontWeight: 800, letterSpacing: -8, lineHeight: 1.05 }}>
            나챗방 <span style={{ color: C.yellow }}>서랍 비서</span>
          </div>
        </Rise>
        <Rise at={tEnd + 14} y={20}>
          <div style={{ marginTop: 26, fontSize: 46, fontWeight: 600, color: C.mute, letterSpacing: -1 }}>
            보내 두고 잊은 것을, 놓치기 전에
          </div>
        </Rise>
        <Rise at={tEnd + 30} y={14}>
          <div style={{ marginTop: 44, display: "flex", gap: 14 }}>
            <Chip color={C.mute} size={24}>
              팀 Lets Glow · 2026 Be My Agent
            </Chip>
          </div>
        </Rise>
        <Rise at={tEnd + 44} y={10}>
          <div style={{ marginTop: 28, fontSize: 22, color: C.dim }}>
            영상 속 수치와 예시는 sample_nachaetbang.txt를 실제 서버 코드로 처리한 결과입니다 · 내레이션은 합성 음성입니다
          </div>
        </Rise>
      </div>
    </Shell>
  );
};
