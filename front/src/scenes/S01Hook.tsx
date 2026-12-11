import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import {
  Card,
  IconCal,
  IconLink,
  IconPin,
  pop,
  prog,
  Rise,
  Shell,
} from "../components";
import { daysBetween, itemById, REAL } from "../data";
import { C, MONO } from "../theme";
import { at } from "../timing";

const IDS = [1, 5, 7, 12, 17, 21];
const FORGET = at(8.05);

export const S01Hook: React.FC = () => {
  const frame = useCurrentFrame();
  const forget = prog(frame, FORGET, 30);
  const base = REAL.parse.base_date;

  return (
    <Shell id="s01" chapter="00 · 시작" accent={C.yellow}>
      <Card
        style={{
          position: "absolute",
          left: 110,
          top: 130,
          width: 800,
          height: 770,
          overflow: "hidden",
        }}
      >
        <div
          style={{
            height: 92,
            display: "flex",
            alignItems: "center",
            gap: 18,
            padding: "0 32px",
            borderBottom: `1.5px solid ${C.line}`,
            backgroundColor: C.card2,
          }}
        >
          <div
            style={{
              width: 50,
              height: 50,
              borderRadius: 18,
              backgroundColor: C.yellow,
              color: C.bg,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontWeight: 800,
              fontSize: 26,
            }}
          >
            나
          </div>
          <div style={{ fontSize: 34, fontWeight: 700 }}>나와의 채팅</div>
          <div style={{ marginLeft: "auto", fontSize: 22, color: C.mute }}>
            sample_nachaetbang.txt
          </div>
        </div>
        <div
          style={{
            padding: "26px 30px",
            display: "flex",
            flexDirection: "column",
            gap: 18,
          }}
        >
          {IDS.map((id, i) => {
            const item = itemById(id);
            const start = at(0.15 + i * 1.22);
            const p = pop(frame, start, 16);
            const days = daysBetween(item.saved_on, base);
            const fade = prog(frame, FORGET + i * 4, 26);
            return (
              <div
                key={id}
                style={{
                  display: "flex",
                  justifyContent: "flex-end",
                  alignItems: "center",
                  gap: 16,
                  opacity: prog(frame, start, 8),
                  transform: `translateY(${(1 - p) * 26}px) scale(${
                    0.92 + 0.08 * p
                  })`,
                  transformOrigin: "100% 50%",
                }}
              >
                <div
                  style={{
                    fontFamily: MONO,
                    fontWeight: 700,
                    fontSize: 24,
                    color: C.coral,
                    opacity: fade,
                    transform: `translateX(${(1 - fade) * 20}px)`,
                    whiteSpace: "nowrap",
                  }}
                >
                  {days}일 전
                </div>
                <div
                  style={{
                    maxWidth: 560,
                    padding: "16px 24px",
                    borderRadius: "24px 24px 6px 24px",
                    fontSize: 30,
                    fontWeight: 600,
                    lineHeight: 1.3,
                    color: interpolate(fade, [0, 1], [0, 1]) > 0.5 ? C.mute : C.bg,
                    backgroundColor: `rgb(${interpolate(fade, [0, 1], [255, 38])}, ${interpolate(
                      fade,
                      [0, 1],
                      [216, 46],
                    )}, ${interpolate(fade, [0, 1], [77, 74])})`,
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    whiteSpace: "nowrap",
                  }}
                >
                  {item.text.replace("https://www.", "")}
                </div>
              </div>
            );
          })}
        </div>
      </Card>

      <div style={{ position: "absolute", left: 1010, top: 190, width: 800 }}>
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            gap: 20,
            opacity: 1 - forget * 0.55,
          }}
        >
          {[
            { t: 0.1, label: "맛집 링크", icon: <IconPin size={44} color={C.mint} />, c: C.mint },
            { t: 1.45, label: "팝업 일정", icon: <IconCal size={44} color={C.yellow} />, c: C.yellow },
            { t: 2.85, label: "신청 마감", icon: <IconLink size={44} color={C.blue} />, c: C.blue },
          ].map((r) => (
            <Rise key={r.label} at={at(r.t)} x={-40} y={0}>
              <div style={{ display: "flex", alignItems: "center", gap: 24 }}>
                <div
                  style={{
                    width: 84,
                    height: 84,
                    borderRadius: 24,
                    border: `1.5px solid ${r.c}66`,
                    backgroundColor: `${r.c}14`,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                  }}
                >
                  {r.icon}
                </div>
                <div style={{ fontSize: 68, fontWeight: 800, letterSpacing: -2 }}>
                  {r.label}
                </div>
              </div>
            </Rise>
          ))}
        </div>
        <Rise at={at(4.35)} style={{ marginTop: 56 }}>
          <div
            style={{
              fontSize: 50,
              fontWeight: 600,
              color: C.mute,
              opacity: 1 - forget * 0.4,
              letterSpacing: -1,
            }}
          >
            일단, <span style={{ color: C.text }}>나에게 보내 둡니다.</span>
          </div>
        </Rise>
        <Rise at={FORGET} y={36} style={{ marginTop: 44 }}>
          <div
            style={{
              fontSize: 104,
              fontWeight: 800,
              letterSpacing: -4,
              color: C.coral,
              lineHeight: 1.1,
            }}
          >
            그리고,
            <br />
            잊어버립니다.
          </div>
        </Rise>
      </div>
    </Shell>
  );
};
