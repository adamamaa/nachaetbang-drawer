import React from "react";
import { useCurrentFrame } from "remotion";
import { Card, Chip, Counter, Heading, prog, Rise, Shell } from "../components";
import { md, REAL, weekdayOf } from "../data";
import { C, MONO } from "../theme";
import { at } from "../timing";

export const S08Board: React.FC = () => {
  const frame = useCurrentFrame();
  const s = REAL.judge.summary;
  const tiles = [
    { t: 3.85, n: s.past_count, unit: "건", label: "이미 지난 일정", color: C.mute },
    { t: 5.6, n: s.urgent_7days_count, unit: "건", label: "7일 이내 마감", color: C.coral },
    { t: 7.75, n: s.forgotten_places_count, unit: "곳", label: "3주 넘게 잊은 장소", color: C.yellow },
    { t: 10.2, n: s.needs_check_count, unit: "건", label: "확인 필요", color: C.blue },
  ];
  const tUrgent = at(12.3);

  return (
    <Shell id="s08" chapter="06 · 점검표" accent={C.coral}>
      <Heading
        step="핵심 결과"
        accent={C.coral}
        title={
          <>
            잊은 것 <span style={{ color: C.coral }}>점검표</span>
          </>
        }
      />
      <Rise at={24} y={14} style={{ position: "absolute", right: 110, top: 212 }}>
        <Chip color={C.mute} size={24}>
          기준일 {REAL.judge.base_date} · 파일에 적힌 저장 날짜
        </Chip>
      </Rise>

      <div
        style={{
          position: "absolute",
          left: 110,
          right: 110,
          top: 330,
          display: "flex",
          gap: 30,
        }}
      >
        {tiles.map((k) => {
          const start = at(k.t);
          const glow = 1 - prog(frame, start + 14, 30);
          return (
            <Rise key={k.label} at={start} y={44} style={{ flex: 1 }}>
              <Card
                accent={k.color}
                style={{
                  height: 262,
                  padding: "26px 34px",
                  boxShadow: `0 0 ${60 * glow}px ${k.color}66, 0 20px 60px #00000055`,
                }}
              >
                <div style={{ fontSize: 31, fontWeight: 700, letterSpacing: -0.6 }}>
                  {k.label}
                </div>
                <div style={{ display: "flex", alignItems: "baseline", gap: 8, marginTop: 4 }}>
                  <div
                    style={{
                      fontSize: 150,
                      fontWeight: 800,
                      letterSpacing: -6,
                      color: k.color,
                      lineHeight: 1.1,
                      fontVariantNumeric: "tabular-nums",
                    }}
                  >
                    <Counter to={k.n} at={start + 4} dur={22} />
                  </div>
                  <div style={{ fontSize: 46, fontWeight: 700, color: k.color }}>
                    {k.unit}
                  </div>
                </div>
              </Card>
            </Rise>
          );
        })}
      </div>

      <div
        style={{
          position: "absolute",
          left: 110,
          right: 110,
          top: 628,
          display: "flex",
          flexDirection: "column",
          gap: 18,
        }}
      >
        {REAL.judge.urgent_7days.map((u, i) => (
          <Rise key={u.id} at={tUrgent + i * 10} x={-50} y={0}>
            <Card
              accent={C.coral}
              style={{
                height: 112,
                padding: "0 34px",
                display: "flex",
                alignItems: "center",
                gap: 30,
              }}
            >
              <div
                style={{
                  fontFamily: MONO,
                  fontWeight: 700,
                  fontSize: 44,
                  color: C.bg,
                  backgroundColor: C.coral,
                  borderRadius: 16,
                  padding: "8px 22px",
                }}
              >
                D-{u.d_day}
              </div>
              <div style={{ fontSize: 42, fontWeight: 700, letterSpacing: -1, flex: 1 }}>
                {u.text}
              </div>
              <div style={{ fontFamily: MONO, fontSize: 30, color: C.mute }}>
                {md(u.date)} ({weekdayOf(u.date)})
              </div>
            </Card>
          </Rise>
        ))}
      </div>
    </Shell>
  );
};
