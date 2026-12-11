import React from "react";
import { useCurrentFrame } from "remotion";
import {
  Chip,
  IconCal,
  IconCheck,
  IconPin,
  pop,
  prog,
  progIO,
  Rise,
  Shell,
} from "../components";
import { C } from "../theme";
import { at } from "../timing";

const Drawer: React.FC = () => {
  const frame = useCurrentFrame();
  const open = progIO(frame, 8, 30);
  const cards = [
    { icon: <IconCal size={54} color={C.yellow} />, c: C.yellow, x: -170, r: -9, d: 26 },
    { icon: <IconCheck size={54} color={C.mint} />, c: C.mint, x: 0, r: 0, d: 32 },
    { icon: <IconPin size={54} color={C.coral} />, c: C.coral, x: 170, r: 9, d: 38 },
  ];
  return (
    <div style={{ position: "relative", width: 560, height: 330 }}>
      {cards.map((k, i) => {
        const p = pop(frame, k.d, 24);
        const bob = Math.sin((frame + i * 20) / 22) * 6;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: 280 - 62 + k.x,
              top: 150 - p * 150 + bob * p,
              width: 124,
              height: 124,
              borderRadius: 30,
              backgroundColor: C.card2,
              border: `2px solid ${k.c}`,
              boxShadow: `0 18px 50px ${k.c}33`,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              opacity: p,
              transform: `rotate(${k.r * p}deg) scale(${0.6 + 0.4 * p})`,
            }}
          >
            {k.icon}
          </div>
        );
      })}
      <div
        style={{
          position: "absolute",
          left: 20,
          top: 190,
          width: 520,
          height: 140,
          borderRadius: 26,
          backgroundColor: "#0F1630",
          border: `2px solid ${C.line}`,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 44,
          top: 206 + open * 34,
          width: 472,
          height: 104,
          borderRadius: 18,
          background: `linear-gradient(180deg, ${C.card2}, ${C.card})`,
          border: `2px solid ${C.blue}88`,
          boxShadow: `0 ${10 + open * 16}px ${30 + open * 20}px #00000077`,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <div
          style={{
            width: 130,
            height: 16,
            borderRadius: 8,
            backgroundColor: C.blue,
            opacity: 0.9,
          }}
        />
      </div>
    </div>
  );
};

export const S03Title: React.FC = () => {
  const frame = useCurrentFrame();
  const line = prog(frame, at(2.3), 30);
  return (
    <Shell id="s03" chapter="Lets Glow" accent={C.blue}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          top: 90,
          bottom: 140,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <Drawer />
        <Rise at={at(0.1)} y={40} dur={22}>
          <div
            style={{
              marginTop: 34,
              fontSize: 150,
              fontWeight: 800,
              letterSpacing: -7,
              lineHeight: 1.05,
            }}
          >
            나챗방 <span style={{ color: C.yellow }}>서랍 비서</span>
          </div>
        </Rise>
        <div
          style={{
            marginTop: 20,
            width: 760 * line,
            height: 4,
            borderRadius: 2,
            background: `linear-gradient(90deg, transparent, ${C.blue}, transparent)`,
          }}
        />
        <Rise at={at(2.3)} y={26} dur={22}>
          <div
            style={{
              marginTop: 30,
              fontSize: 50,
              fontWeight: 600,
              letterSpacing: -1.2,
              color: C.text,
              textAlign: "center",
            }}
          >
            나에게 보내 두고 잊은 것을,{" "}
            <span style={{ color: C.mint }}>놓치기 전에</span> 일정과 지도로
          </div>
        </Rise>
        <Rise at={at(5.2)} y={16}>
          <div style={{ marginTop: 40 }}>
            <Chip color={C.mute} size={24}>
              2026 Be My Agent 공모전 · 팀 Lets Glow
            </Chip>
          </div>
        </Rise>
      </div>
    </Shell>
  );
};
