import React from "react";
import { useCurrentFrame } from "remotion";
import { Chip, CodeWindow, Heading, prog, Rise, Shell } from "../components";
import { REAL } from "../data";
import { C, MONO } from "../theme";
import { at } from "../timing";

const LINES = REAL.rawLines.slice(0, 12);
const LH = 39;
const MSG = /^\[(.+?)\] \[(.+?)\] (.*)$/;

const RawLine: React.FC<{ line: string }> = ({ line }) => {
  const m = MSG.exec(line);
  if (m) {
    return (
      <>
        <span style={{ color: C.dim }}>
          [{m[1]}] [{m[2]}]{" "}
        </span>
        <span style={{ color: C.text }}>{m[3]}</span>
      </>
    );
  }
  if (line.startsWith("-----")) {
    return <span style={{ color: C.blue }}>{line.replace(/-{5,}/g, "─────")}</span>;
  }
  return <span style={{ color: C.mute }}>{line || " "}</span>;
};

export const S05Parse: React.FC = () => {
  const frame = useCurrentFrame();
  const tScan = at(2.4);
  const tBase = at(8.35);
  const scan = prog(frame, tScan, 120);
  const baseOn = prog(frame, tBase, 16);
  const items = REAL.parse.items.slice(0, 4);

  return (
    <Shell
      id="s05"
      chapter="03 · 읽기"
      accent={C.yellow}
      note="화면의 값은 sample_nachaetbang.txt를 실제 서버 코드로 처리한 결과입니다."
    >
      <Heading
        step="STEP 1 · parse_export"
        accent={C.yellow}
        title={
          <>
            텍스트 한 줄을, <span style={{ color: C.yellow }}>날짜가 붙은 메모</span>로
          </>
        }
      />
      <CodeWindow
        title="sample_nachaetbang.txt"
        style={{ position: "absolute", left: 110, top: 336, width: 800, height: 540 }}
      >
        <div
          style={{
            position: "absolute",
            left: 0,
            right: 0,
            top: 8 + scan * LH * 11,
            height: LH,
            background: `linear-gradient(90deg, ${C.yellow}00, ${C.yellow}2e, ${C.yellow}00)`,
            opacity: scan > 0 && scan < 1 ? 1 : 0,
          }}
        />
        <div
          style={{
            position: "absolute",
            left: 12,
            right: 12,
            top: 8 + LH,
            height: LH,
            borderRadius: 10,
            border: `2px solid ${C.yellow}`,
            backgroundColor: `${C.yellow}18`,
            opacity: baseOn,
          }}
        />
        <div style={{ padding: "8px 26px", fontFamily: MONO, fontSize: 22 }}>
          {LINES.map((l, i) => (
            <div
              key={i}
              style={{
                height: LH,
                lineHeight: `${LH}px`,
                whiteSpace: "nowrap",
                overflow: "hidden",
                textOverflow: "ellipsis",
                opacity: prog(frame, 10 + i * 3, 10),
              }}
            >
              <RawLine line={l} />
            </div>
          ))}
        </div>
      </CodeWindow>

      <svg width={1920} height={1080} style={{ position: "absolute", left: 0, top: 0 }}>
        <line
          x1={922}
          y1={606}
          x2={922 + 66 * prog(frame, tScan + 10, 20)}
          y2={606}
          stroke={C.yellow}
          strokeWidth={4}
          strokeLinecap="round"
        />
        <polygon
          points="986,594 1002,606 986,618"
          fill={C.yellow}
          opacity={prog(frame, tScan + 26, 8)}
        />
      </svg>

      <CodeWindow
        title="items[ ]  ·  JSON"
        accent={C.yellow}
        style={{ position: "absolute", left: 1010, top: 336, width: 800, height: 540 }}
      >
        <div style={{ padding: "16px 26px", fontFamily: MONO, fontSize: 22 }}>
          {items.map((it, i) => {
            const start = tScan + 24 + i * 22;
            const p = prog(frame, start, 14);
            return (
              <div
                key={it.id}
                style={{
                  marginBottom: 12,
                  padding: "12px 18px",
                  borderRadius: 14,
                  backgroundColor: "#141C3A",
                  border: `1px solid ${C.line}`,
                  opacity: p,
                  transform: `translateX(${(1 - p) * -30}px)`,
                  lineHeight: 1.5,
                }}
              >
                <span style={{ color: C.dim }}>{"{ "}</span>
                <span style={{ color: C.blue }}>id</span>
                <span style={{ color: C.dim }}>: </span>
                <span style={{ color: C.coral }}>{it.id}</span>
                <span style={{ color: C.dim }}>, </span>
                <span style={{ color: C.blue }}>saved_on</span>
                <span style={{ color: C.dim }}>: </span>
                <span style={{ color: C.yellow }}>"{it.saved_on}"</span>
                <span style={{ color: C.dim }}>,</span>
                <br />
                <span style={{ color: C.blue }}>&nbsp;&nbsp;text</span>
                <span style={{ color: C.dim }}>: </span>
                <span style={{ color: C.mint }}>"{it.text}"</span>
                <span style={{ color: C.dim }}>{" }"}</span>
              </div>
            );
          })}
          <div
            style={{
              color: C.mute,
              fontSize: 22,
              opacity: prog(frame, tScan + 120, 14),
            }}
          >
            … 총 {REAL.parse.total_count}건
          </div>
        </div>
      </CodeWindow>

      <div
        style={{
          position: "absolute",
          right: 110,
          top: 130,
          display: "flex",
          flexDirection: "column",
          alignItems: "flex-end",
          gap: 12,
        }}
      >
        <Rise at={at(5.6)} y={14}>
          <Chip color={C.mint} size={26}>
            메모 {REAL.parse.total_count}건
          </Chip>
        </Rise>
        <Rise at={tBase} y={14}>
          <Chip color={C.yellow} size={26}>
            기준일 {REAL.parse.base_date}
          </Chip>
        </Rise>
        <Rise at={tBase + 40} y={14}>
          <Chip color={C.mute} size={22} mono>
            file_hash {REAL.parse.file_hash}
          </Chip>
        </Rise>
      </div>
    </Shell>
  );
};
