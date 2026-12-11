import React from "react";
import { useCurrentFrame } from "remotion";
import {
  Card,
  Chip,
  Heading,
  IconBot,
  IconDoc,
  IconLink,
  IconPin,
  IconUser,
  prog,
  Rise,
  Shell,
} from "../components";
import { REAL } from "../data";
import { C, MONO } from "../theme";
import { at } from "../timing";

const ROW_H = 74;
const MCP = { x: 1000, y: 316, w: 470, h: 96 + ROW_H * 6 + 14 };
const rowY = (i: number) => MCP.y + 96 + ROW_H * i + ROW_H / 2;

/** 점이 흘러가는 연결선 */
const Flow: React.FC<{
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  start: number;
  color: string;
}> = ({ x1, y1, x2, y2, start, color }) => {
  const frame = useCurrentFrame();
  const p = prog(frame, start, 16);
  const len = Math.hypot(x2 - x1, y2 - y1);
  const t = ((frame - start) % 40) / 40;
  const on = frame > start + 14;
  return (
    <svg
      width={1920}
      height={1080}
      style={{ position: "absolute", left: 0, top: 0 }}
    >
      <line
        x1={x1}
        y1={y1}
        x2={x1 + (x2 - x1) * p}
        y2={y1 + (y2 - y1) * p}
        stroke={color}
        strokeWidth={3}
        strokeDasharray="2 12"
        strokeLinecap="round"
        opacity={p > 0 ? 0.8 : 0}
      />
      {on ? (
        <circle
          cx={x1 + (x2 - x1) * t}
          cy={y1 + (y2 - y1) * t}
          r={7}
          fill={color}
          opacity={len > 0 ? 1 - Math.abs(t - 0.5) * 1.2 : 0}
        />
      ) : null}
      <polygon
        points="-12,-8 0,0 -12,8"
        fill={color}
        opacity={p}
        transform={`translate(${x2}, ${y2}) rotate(${
          (Math.atan2(y2 - y1, x2 - x1) * 180) / Math.PI
        })`}
      />
    </svg>
  );
};

const Node: React.FC<{
  start: number;
  x: number;
  y: number;
  w: number;
  h: number;
  color: string;
  icon: React.ReactNode;
  title: string;
  sub: string;
}> = ({ start, x, y, w, h, color, icon, title, sub }) => (
  <Rise
    at={start}
    y={30}
    style={{ position: "absolute", left: x, top: y, width: w, height: h }}
  >
    <Card
      accent={color}
      style={{
        height: "100%",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        gap: 10,
        textAlign: "center",
      }}
    >
      {icon}
      <div style={{ fontSize: 36, fontWeight: 800, letterSpacing: -1 }}>
        {title}
      </div>
      <div style={{ fontSize: 24, color: C.mute, fontWeight: 500 }}>{sub}</div>
    </Card>
  </Rise>
);

export const S04Arch: React.FC = () => {
  const frame = useCurrentFrame();
  const tUser = at(2.3);
  const tAgent = at(4.6);
  const tMcp = at(6.2);
  const tKakao = at(9.3);
  const tTreg = at(12.4);
  const midY = 580;

  return (
    <Shell id="s04" chapter="02 · 구조" accent={C.blue}>
      <Heading
        step="ARCHITECTURE"
        title={
          <>
            에이전트 하나, <span style={{ color: C.blue }}>도구 여섯 개</span>
          </>
        }
      />
      <Flow x1={370} y1={midY} x2={478} y2={midY} start={tUser + 30} color={C.yellow} />
      <Flow x1={830} y1={midY} x2={988} y2={midY} start={tAgent + 24} color={C.blue} />
      <Flow x1={MCP.x + MCP.w} y1={rowY(2)} x2={1568} y2={470} start={tKakao} color={C.mint} />
      <Flow x1={MCP.x + MCP.w} y1={rowY(3)} x2={1568} y2={720} start={tTreg} color={C.violet} />

      <Node
        start={tUser}
        x={110}
        y={midY - 120}
        w={260}
        h={240}
        color={C.yellow}
        icon={<IconUser size={60} color={C.yellow} />}
        title="사용자"
        sub="대화 내보내기 .txt"
      />
      <Node
        start={tAgent}
        x={490}
        y={midY - 120}
        w={340}
        h={240}
        color={C.blue}
        icon={<IconBot size={60} color={C.blue} />}
        title="빌더 에이전트"
        sub="표현 찾기 · 결과 정리"
      />

      <Rise
        at={tMcp}
        y={30}
        style={{
          position: "absolute",
          left: MCP.x,
          top: MCP.y,
          width: MCP.w,
          height: MCP.h,
        }}
      >
        <Card accent={C.blue} style={{ height: "100%", overflow: "hidden" }}>
          <div
            style={{
              height: 96,
              padding: "0 28px",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              borderBottom: `1.5px solid ${C.line}`,
              backgroundColor: C.card2,
            }}
          >
            <div style={{ fontSize: 36, fontWeight: 800, letterSpacing: -1 }}>
              MCP 서버
            </div>
            <Chip color={C.blue} size={22} mono>
              tools × {REAL.tools.length}
            </Chip>
          </div>
          {REAL.tools.map((t, i) => {
            const start = tMcp + 12 + i * 7;
            const p = prog(frame, start, 14);
            const hot =
              (i === 2 && frame > tKakao) || (i === 3 && frame > tTreg);
            const col = i === 2 ? C.mint : C.violet;
            return (
              <div
                key={t.name}
                style={{
                  height: ROW_H,
                  padding: "0 28px",
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "center",
                  borderBottom:
                    i < 5 ? `1px solid ${C.line}` : "1px solid transparent",
                  opacity: p,
                  transform: `translateX(${(1 - p) * 24}px)`,
                  backgroundColor: hot ? `${col}1c` : "transparent",
                }}
              >
                <div
                  style={{
                    fontFamily: MONO,
                    fontWeight: 700,
                    fontSize: 25,
                    color: hot ? col : C.text,
                  }}
                >
                  {t.name}
                </div>
                <div style={{ fontSize: 20, color: C.mute, marginTop: 3 }}>
                  {t.title}
                </div>
              </div>
            );
          })}
        </Card>
      </Rise>

      <Node
        start={tKakao}
        x={1580}
        y={385}
        w={230}
        h={170}
        color={C.mint}
        icon={<IconPin size={44} color={C.mint} />}
        title="카카오 로컬"
        sub="장소 검색 API"
      />
      <Node
        start={tTreg}
        x={1580}
        y={635}
        w={230}
        h={170}
        color={C.violet}
        icon={<IconLink size={44} color={C.violet} />}
        title="Treg"
        sub="링크 본문 조회 API"
      />
      <Rise
        at={tUser + 10}
        style={{ position: "absolute", left: 110, top: midY + 150, width: 260 }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: 10,
            fontSize: 22,
            color: C.mute,
          }}
        >
          <IconDoc size={24} color={C.mute} /> 로그인 없이
        </div>
      </Rise>
    </Shell>
  );
};
