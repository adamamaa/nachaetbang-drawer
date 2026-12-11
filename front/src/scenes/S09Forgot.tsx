import React from "react";
import { useCurrentFrame } from "remotion";
import {
  Card,
  Chip,
  Heading,
  IconBell,
  IconCal,
  IconPin,
  prog,
  Rise,
  Shell,
} from "../components";
import { mdKo, REAL, weekdayOf } from "../data";
import { C, MONO } from "../theme";
import { at } from "../timing";

export const S09Forgot: React.FC = () => {
  const frame = useCurrentFrame();
  const forgotten = REAL.judge.places.filter((p) => p.forgotten_3weeks);
  const maxDays = Math.max(...forgotten.map((p) => p.days_old));
  const revisit = REAL.events.find((e) => e.title.startsWith("다시 보기"))!;
  const names = revisit.title.replace("다시 보기: ", "").split(", ");
  const tCal = at(4.5);
  const [hh, mm] = (revisit.start_time ?? "11:00").split(":").map(Number);
  const timeKo = `${hh < 12 ? "오전" : "오후"} ${hh % 12 === 0 ? 12 : hh % 12}:${String(mm).padStart(2, "0")}`;

  return (
    <Shell id="s09" chapter="07 · 잊은 장소" accent={C.yellow}>
      <Heading
        step="FORGOTTEN PLACES"
        accent={C.yellow}
        title={
          <>
            묵혀 둔 가게를, <span style={{ color: C.yellow }}>이번 토요일로</span>
          </>
        }
      />
      <div
        style={{
          position: "absolute",
          left: 110,
          top: 336,
          width: 900,
          display: "flex",
          flexDirection: "column",
          gap: 20,
        }}
      >
        {forgotten.map((p, i) => {
          const start = at(0.3) + i * 9;
          const bar = prog(frame, start + 8, 34);
          return (
            <Rise key={p.id} at={start} x={-40} y={0}>
              <Card style={{ height: 120, padding: "18px 30px" }}>
                <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
                  <IconPin size={34} color={C.yellow} />
                  <div style={{ fontSize: 36, fontWeight: 700, letterSpacing: -0.8 }}>
                    {p.place_name}
                  </div>
                  {p.duplicate_count > 1 ? (
                    <Chip color={C.mint} size={19}>
                      {p.duplicate_count}번 저장
                    </Chip>
                  ) : null}
                  <div
                    style={{
                      marginLeft: "auto",
                      fontFamily: MONO,
                      fontWeight: 700,
                      fontSize: 36,
                      color: C.yellow,
                    }}
                  >
                    {Math.round(p.days_old * bar)}일째
                  </div>
                </div>
                <div
                  style={{
                    marginTop: 16,
                    height: 12,
                    borderRadius: 6,
                    backgroundColor: C.line,
                    overflow: "hidden",
                  }}
                >
                  <div
                    style={{
                      width: `${(p.days_old / maxDays) * 100 * bar}%`,
                      height: "100%",
                      borderRadius: 6,
                      background: `linear-gradient(90deg, ${C.yellow}, ${C.coral})`,
                    }}
                  />
                </div>
              </Card>
            </Rise>
          );
        })}
      </div>

      <Rise
        at={tCal}
        y={44}
        dur={22}
        style={{ position: "absolute", left: 1070, top: 336, width: 740, height: 540 }}
      >
        <Card accent={C.mint} style={{ height: "100%", padding: "34px 40px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
            <IconCal size={38} color={C.mint} />
            <div style={{ fontSize: 30, fontWeight: 700, color: C.mint }}>
              다시 보기 일정
            </div>
          </div>
          <div
            style={{
              marginTop: 18,
              fontSize: 92,
              fontWeight: 800,
              letterSpacing: -4,
              lineHeight: 1.1,
            }}
          >
            {mdKo(revisit.date)}{" "}
            <span style={{ color: C.mint }}>({weekdayOf(revisit.date)})</span>
          </div>
          <div style={{ fontFamily: MONO, fontWeight: 700, fontSize: 44, color: C.mute, marginTop: 6 }}>
            {timeKo}
          </div>
          <div style={{ marginTop: 26, display: "flex", flexDirection: "column", gap: 12 }}>
            {names.map((n, i) => (
              <div
                key={n}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 12,
                  fontSize: 30,
                  fontWeight: 600,
                  opacity: prog(frame, tCal + 24 + i * 8, 12),
                }}
              >
                <IconPin size={28} color={C.mint} /> {n}
              </div>
            ))}
          </div>
          <div
            style={{
              marginTop: 24,
              display: "flex",
              alignItems: "center",
              gap: 12,
              fontSize: 24,
              color: C.mute,
              opacity: prog(frame, tCal + 56, 12),
            }}
          >
            <IconBell size={26} color={C.mute} /> 잊은 장소 3곳을 한 일정으로 묶습니다
          </div>
        </Card>
      </Rise>
    </Shell>
  );
};
