import React from "react";
import { useCurrentFrame } from "remotion";
import { Card, Counter, Heading, prog, Rise, Shell } from "../components";
import { C, MONO } from "../theme";
import { at } from "../timing";

const StatCard: React.FC<{
  start: number;
  color: string;
  value: React.ReactNode;
  unit: string;
  label: string;
  source: string;
  children: React.ReactNode;
}> = ({ start, color, value, unit, label, source, children }) => (
  <Rise at={start} y={50} dur={22} style={{ flex: 1 }}>
    <Card accent={color} style={{ height: 440, padding: "38px 42px" }}>
      <div style={{ display: "flex", alignItems: "baseline", gap: 8 }}>
        <div
          style={{
            fontSize: 132,
            fontWeight: 800,
            letterSpacing: -5,
            color,
            lineHeight: 1,
            fontVariantNumeric: "tabular-nums",
          }}
        >
          {value}
        </div>
        <div style={{ fontSize: 60, fontWeight: 800, color }}>{unit}</div>
      </div>
      <div style={{ marginTop: 18, fontSize: 36, fontWeight: 700, letterSpacing: -0.8 }}>
        {label}
      </div>
      <div style={{ marginTop: 30, height: 84 }}>{children}</div>
      <div style={{ marginTop: 22, fontSize: 22, color: C.mute }}>
        출처: {source}
      </div>
    </Card>
  </Rise>
);

export const S02Problem: React.FC = () => {
  const frame = useCurrentFrame();
  const t1 = at(0.1);
  const t2 = at(3.7);
  const t2n = at(7.4);
  const t3 = at(10.6);
  const t4 = at(14.5);
  const bar1 = prog(frame, t1 + 8, 40);
  const bar3 = prog(frame, t3 + 8, 40);
  const end = prog(frame, t4, 20);

  return (
    <Shell id="s02" chapter="01 · 문제" accent={C.coral}>
      <Heading
        step="PROBLEM"
        accent={C.coral}
        title={
          <>
            저장은 쉽고, <span style={{ color: C.coral }}>다시 꺼내기</span>는 어렵습니다
          </>
        }
      />
      <div
        style={{
          position: "absolute",
          left: 110,
          right: 110,
          top: 340,
          display: "flex",
          gap: 36,
        }}
      >
        <StatCard
          start={t1}
          color={C.yellow}
          value={<Counter to={98.9} at={t1 + 6} dur={40} decimals={1} />}
          unit="%"
          label="카카오톡 · 국내 SNS 이용률 1위"
          source="한국언론진흥재단 (2024)"
        >
          <div
            style={{
              height: 22,
              borderRadius: 11,
              backgroundColor: C.line,
              overflow: "hidden",
              marginTop: 30,
            }}
          >
            <div
              style={{
                width: `${bar1 * 98.9}%`,
                height: "100%",
                backgroundColor: C.yellow,
                borderRadius: 11,
              }}
            />
          </div>
        </StatCard>
        <StatCard
          start={t2}
          color={C.coral}
          value={<Counter to={16} at={t2n} dur={36} />}
          unit="%"
          label="북마크를 다시 찾아 쓴 비율"
          source="Bergman 외 (2021), 북마크 250개 추적"
        >
          <div style={{ display: "flex", flexWrap: "wrap", gap: 9, width: 440 }}>
            {Array.from({ length: 25 }).map((_, i) => {
              const lit = i < 4 && frame > t2n + 10 + i * 5;
              return (
                <div
                  key={i}
                  style={{
                    width: 24,
                    height: 24,
                    borderRadius: 7,
                    backgroundColor: lit ? C.coral : C.line,
                    opacity: prog(frame, t2 + 10 + i, 10),
                  }}
                />
              );
            })}
          </div>
        </StatCard>
        <StatCard
          start={t3}
          color={C.mint}
          value={<Counter to={15.7} at={t3 + 6} dur={40} decimals={1} />}
          unit="일"
          label="팝업스토어 평균 운영 기간"
          source="Open Ads (2025.06, 업계 조사)"
        >
          <div style={{ position: "relative", marginTop: 30 }}>
            <div
              style={{
                height: 22,
                borderRadius: 11,
                backgroundColor: C.line,
                overflow: "hidden",
              }}
            >
              <div
                style={{
                  width: `${bar3 * 100}%`,
                  height: "100%",
                  backgroundColor: C.mint,
                  borderRadius: 11,
                }}
              />
            </div>
            <div
              style={{
                position: "absolute",
                left: `${(14 / 15.7) * 100}%`,
                top: -12,
                width: 4,
                height: 46,
                backgroundColor: C.coral,
                opacity: end,
              }}
            />
            <div
              style={{
                position: "absolute",
                left: `${(14 / 15.7) * 100 - 16}%`,
                top: 40,
                fontFamily: MONO,
                fontWeight: 700,
                fontSize: 22,
                color: C.coral,
                opacity: end,
              }}
            >
              2주(14일)
            </div>
          </div>
        </StatCard>
      </div>
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: 818,
          textAlign: "center",
          fontSize: 52,
          fontWeight: 800,
          letterSpacing: -1.5,
          opacity: end,
          transform: `translateY(${(1 - end) * 24}px)`,
        }}
      >
        2주만 잊어도, <span style={{ color: C.coral }}>기회는 사라집니다</span>
      </div>
    </Shell>
  );
};
