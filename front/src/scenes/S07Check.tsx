import React from "react";
import { useCurrentFrame } from "remotion";
import {
  Card,
  Chip,
  Heading,
  IconWarn,
  pop,
  prog,
  Rise,
  Shell,
} from "../components";
import { REAL } from "../data";
import { C, MONO } from "../theme";
import { at } from "../timing";

const need = (id: number) => REAL.judge.needs_check.find((n) => n.id === id)!;
const WEEK = ["일", "월", "화", "수", "목", "금", "토"];

/** 2026년 12월 달력 (요일은 실제 날짜로 계산) */
const MiniCal: React.FC<{ start: number }> = ({ start }) => {
  const frame = useCurrentFrame();
  const first = new Date(Date.UTC(2026, 11, 1)).getUTCDay();
  const cells: (number | null)[] = [
    ...Array.from({ length: first }, () => null),
    ...Array.from({ length: 14 - first }, (_, i) => i + 1),
  ];
  const ring = pop(frame, start, 18);
  const wrong = prog(frame, start + 14, 14);
  const CW = 96;
  return (
    <div style={{ width: CW * 7 }}>
      <div style={{ fontSize: 26, fontWeight: 700, color: C.mute, marginBottom: 10 }}>
        2026년 12월
      </div>
      <div style={{ display: "flex" }}>
        {WEEK.map((w, i) => (
          <div
            key={w}
            style={{
              width: CW,
              textAlign: "center",
              fontSize: 26,
              fontWeight: 700,
              padding: "8px 0",
              borderRadius: 12,
              color: i === 0 ? C.mint : i === 6 ? C.coral : C.mute,
              backgroundColor:
                i === 0
                  ? `rgba(94,234,212,${0.18 * ring})`
                  : i === 6
                    ? `rgba(255,122,107,${0.16 * wrong})`
                    : "transparent",
              textDecoration: i === 6 && wrong > 0.6 ? "line-through" : "none",
            }}
          >
            {w}
          </div>
        ))}
      </div>
      <div style={{ display: "flex", flexWrap: "wrap", marginTop: 6 }}>
        {cells.map((d, i) => (
          <div
            key={i}
            style={{
              width: CW,
              height: 88,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              position: "relative",
              fontFamily: MONO,
              fontSize: 30,
              fontWeight: d === 6 ? 700 : 400,
              color: d === 6 ? C.text : C.dim,
            }}
          >
            {d === 6 ? (
              <div
                style={{
                  position: "absolute",
                  width: 64,
                  height: 64,
                  borderRadius: 32,
                  border: `3px solid ${C.mint}`,
                  backgroundColor: `${C.mint}22`,
                  transform: `scale(${ring})`,
                  opacity: ring,
                }}
              />
            ) : null}
            <span style={{ position: "relative" }}>{d ?? ""}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

const Reason: React.FC<{ color?: string; children: React.ReactNode }> = ({
  color = C.yellow,
  children,
}) => (
  <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
    <IconWarn size={30} color={color} />
    <div style={{ fontSize: 27, fontWeight: 600, color }}>{children}</div>
  </div>
);

export const S07Check: React.FC = () => {
  const frame = useCurrentFrame();
  const tA = at(3.6);
  const tCal = at(6.6);
  const side = [
    { id: 29, t: at(8.7) },
    { id: 26, t: at(10.75) },
    { id: 30, t: at(11.75) },
  ];
  const tEnd = at(13.25);
  const links = REAL.judge.needs_check.filter((n) => n.reason.startsWith("링크만")).length;

  return (
    <Shell id="s07" chapter="05 · 확인 필요" accent={C.yellow}>
      <Heading
        step="NEEDS CHECK"
        accent={C.yellow}
        title={
          <>
            애매하면, <span style={{ color: C.yellow }}>억지로 확정하지 않습니다</span>
          </>
        }
      />
      <Rise
        at={tA}
        y={40}
        style={{ position: "absolute", left: 110, top: 336, width: 820, height: 540 }}
      >
        <Card accent={C.yellow} style={{ height: "100%", padding: "34px 42px" }}>
          <div style={{ fontSize: 54, fontWeight: 800, letterSpacing: -1.6 }}>
            “12월 6일 <span style={{ color: C.coral }}>토</span> 결혼식”
          </div>
          <div style={{ marginTop: 26 }}>
            <MiniCal start={tCal} />
          </div>
          <div style={{ marginTop: 26, opacity: prog(frame, tCal + 16, 14) }}>
            <Reason>{need(23).reason}</Reason>
          </div>
        </Card>
      </Rise>

      <div
        style={{
          position: "absolute",
          left: 980,
          top: 336,
          width: 830,
          display: "flex",
          flexDirection: "column",
          gap: 24,
        }}
      >
        {side.map(({ id, t }) => {
          const n = need(id);
          return (
            <Rise key={id} at={t} x={50} y={0}>
              <Card style={{ padding: "26px 34px", height: 138 }}>
                <div style={{ fontSize: 36, fontWeight: 700, letterSpacing: -0.8 }}>
                  “{n.text}”
                </div>
                <div style={{ marginTop: 12 }}>
                  <Reason>{n.reason}</Reason>
                </div>
              </Card>
            </Rise>
          );
        })}
        <Rise at={tEnd} y={20}>
          <div style={{ display: "flex", gap: 14, alignItems: "center" }}>
            <Chip color={C.yellow} size={30}>
              확인 필요 {REAL.judge.summary.needs_check_count}건 · 이유와 함께 분리
            </Chip>
            <Chip color={C.mute} size={22}>
              링크만 있는 줄 {links}건 포함
            </Chip>
          </div>
        </Rise>
      </div>
    </Shell>
  );
};
