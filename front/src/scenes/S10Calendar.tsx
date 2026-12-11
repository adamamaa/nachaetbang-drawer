import React from "react";
import { useCurrentFrame } from "remotion";
import {
  Chip,
  CodeWindow,
  Heading,
  IconBell,
  IconCal,
  IconPin,
  prog,
  Rise,
  Shell,
} from "../components";
import { md, REAL, weekdayOf } from "../data";
import { C, MONO } from "../theme";
import { at } from "../timing";

const ALL = REAL.calendar.ics_content.split(/\r?\n/);
const START = ALL.indexOf("BEGIN:VEVENT");
const END = ALL.indexOf("END:VEVENT");
const LINES = ALL.slice(START, END + 1).filter((l) => !l.startsWith("DTSTAMP"));
const A0 = LINES.indexOf("BEGIN:VALARM");
const A1 = LINES.indexOf("END:VALARM");
const LH = 37;

export const S10Calendar: React.FC = () => {
  const frame = useCurrentFrame();
  const tList = at(2.6);
  const tAlarm = at(6.3);
  const alarm = prog(frame, tAlarm, 16);

  return (
    <Shell id="s10" chapter="08 · 돌려주기" accent={C.mint}>
      <Heading
        step="STEP 3 · make_calendar"
        accent={C.mint}
        title={
          <>
            <span style={{ color: C.mint }}>캘린더 파일</span>과 링크로 돌려드립니다
          </>
        }
      />
      <CodeWindow
        title=".ics  ·  첫 번째 일정"
        style={{ position: "absolute", left: 110, top: 336, width: 800, height: 540 }}
      >
        <div
          style={{
            position: "absolute",
            left: 12,
            right: 12,
            top: 10 + A0 * LH,
            height: (A1 - A0 + 1) * LH,
            borderRadius: 12,
            border: `2px solid ${C.mint}`,
            backgroundColor: `${C.mint}14`,
            opacity: alarm,
          }}
        />
        <div style={{ padding: "10px 26px", fontFamily: MONO, fontSize: 21 }}>
          {LINES.map((l, i) => {
            const idx = l.indexOf(":");
            const k = idx > 0 ? l.slice(0, idx) : l;
            const v = idx > 0 ? l.slice(idx) : "";
            return (
              <div
                key={i}
                style={{
                  height: LH,
                  lineHeight: `${LH}px`,
                  whiteSpace: "nowrap",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  opacity: prog(frame, 12 + i * 3, 10),
                }}
              >
                <span style={{ color: i >= A0 && i <= A1 ? C.mint : C.blue }}>{k}</span>
                <span style={{ color: C.text }}>{v}</span>
              </div>
            );
          })}
        </div>
        <div
          style={{
            position: "absolute",
            right: 24,
            top: 10 + A0 * LH + 8,
            opacity: alarm,
          }}
        >
          <Chip color={C.mint} size={20}>
            <IconBell size={22} color={C.mint} /> 전날 오전 9시 알림 (VALARM)
          </Chip>
        </div>
      </CodeWindow>

      <div
        style={{
          position: "absolute",
          left: 980,
          top: 336,
          width: 830,
          display: "flex",
          flexDirection: "column",
          gap: 11,
        }}
      >
        {REAL.events.map((e, i) => {
          const start = tList + i * 9;
          const revisit = e.title.startsWith("다시 보기");
          const col = revisit ? C.yellow : C.mint;
          return (
            <Rise key={e.title} at={start} x={40} y={0}>
              <div
                style={{
                  height: 68,
                  display: "flex",
                  alignItems: "center",
                  gap: 20,
                  padding: "0 22px",
                  borderRadius: 18,
                  backgroundColor: C.card,
                  border: `1.5px solid ${C.line}`,
                }}
              >
                <div
                  style={{
                    width: 150,
                    fontFamily: MONO,
                    fontWeight: 700,
                    fontSize: 25,
                    color: col,
                    whiteSpace: "nowrap",
                  }}
                >
                  {md(e.date)} ({weekdayOf(e.date)})
                </div>
                <div
                  style={{
                    flex: 1,
                    fontSize: 27,
                    fontWeight: 600,
                    letterSpacing: -0.6,
                    whiteSpace: "nowrap",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                  }}
                >
                  {e.title}
                </div>
                <div style={{ opacity: prog(frame, tAlarm + i * 4, 10) }}>
                  <IconBell size={28} color={col} />
                </div>
              </div>
            </Rise>
          );
        })}
        <div style={{ display: "flex", gap: 14, marginTop: 10 }}>
          <Rise at={at(8.6)} y={16}>
            <Chip color={C.mint} size={24}>
              <IconCal size={26} color={C.mint} /> .ics 파일 1개 · 일정 {REAL.events.length}건
            </Chip>
          </Rise>
          <Rise at={at(10.2)} y={16}>
            <Chip color={C.blue} size={24}>
              구글 캘린더 링크
            </Chip>
          </Rise>
          <Rise at={at(12.4)} y={16}>
            <Chip color={C.yellow} size={24}>
              <IconPin size={26} color={C.yellow} /> 카카오맵 링크
            </Chip>
          </Rise>
        </div>
      </div>
    </Shell>
  );
};
