import React from "react";
import { useCurrentFrame } from "remotion";
import {
  Card,
  Chip,
  Counter,
  Heading,
  IconCal,
  IconDoc,
  IconPin,
  prog,
  Rise,
  Shell,
} from "../components";
import { REAL, weekdayOf } from "../data";
import { C, MONO } from "../theme";
import { at } from "../timing";

const Mark: React.FC<{
  color: string;
  tag: string;
  start: number;
  children: React.ReactNode;
}> = ({ color, tag, start, children }) => {
  const frame = useCurrentFrame();
  const p = prog(frame, start, 14);
  return (
    <span style={{ position: "relative", display: "inline-block" }}>
      <span
        style={{
          position: "absolute",
          left: -6,
          right: -6,
          top: 2,
          bottom: 0,
          borderRadius: 10,
          backgroundColor: `${color}30`,
          borderBottom: `4px solid ${color}`,
          transform: `scaleX(${p})`,
          transformOrigin: "0 50%",
        }}
      />
      <span style={{ position: "relative", color: p > 0.5 ? color : C.text }}>
        {children}
      </span>
      <span
        style={{
          position: "absolute",
          left: -6,
          top: -34,
          fontFamily: MONO,
          fontWeight: 700,
          fontSize: 20,
          color,
          opacity: p,
          whiteSpace: "nowrap",
        }}
      >
        {tag}
      </span>
    </span>
  );
};

const Bucket: React.FC<{
  start: number;
  color: string;
  icon: React.ReactNode;
  label: string;
  n: number;
  unit: string;
  sub: string;
  dots: number;
}> = ({ start, color, icon, label, n, unit, sub, dots }) => {
  const frame = useCurrentFrame();
  return (
    <Rise at={start} y={40} style={{ flex: 1 }}>
      <Card
        accent={color}
        style={{
          height: 250,
          padding: "26px 34px",
          display: "flex",
          gap: 26,
          alignItems: "center",
        }}
      >
        <div style={{ width: 230 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            {icon}
            <div style={{ fontSize: 34, fontWeight: 700 }}>{label}</div>
          </div>
          <div style={{ display: "flex", alignItems: "baseline", gap: 6, marginTop: 6 }}>
            <div
              style={{
                fontSize: 112,
                fontWeight: 800,
                color,
                letterSpacing: -4,
                lineHeight: 1.05,
                fontVariantNumeric: "tabular-nums",
              }}
            >
              <Counter to={n} at={start + 6} dur={26} />
            </div>
            <div style={{ fontSize: 40, fontWeight: 700, color }}>{unit}</div>
          </div>
          <div style={{ fontSize: 21, color: C.mute }}>{sub}</div>
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 10, width: 230 }}>
          {Array.from({ length: dots }).map((_, i) => (
            <div
              key={i}
              style={{
                width: 30,
                height: 30,
                borderRadius: 9,
                backgroundColor: color,
                opacity: prog(frame, start + 8 + i * 1.6, 8) * 0.9,
                transform: `scale(${prog(frame, start + 8 + i * 1.6, 8)})`,
              }}
            />
          ))}
        </div>
      </Card>
    </Rise>
  );
};

export const S06Judge: React.FC = () => {
  const frame = useCurrentFrame();
  const tAi = at(2.3);
  const tCode = at(6.95);
  const tB = at(10.5);
  const s = REAL.judge.summary;
  const past = REAL.judge.past_schedules.find((p) => p.id === 5)!;
  const onion = REAL.judge.places.find((p) => p.id === 2)!;
  const memoCount = REAL.judge.places.reduce((a, p) => a + p.duplicate_count, 0);
  const code = prog(frame, tCode, 18);

  const Row: React.FC<{
    top: number;
    memo: React.ReactNode;
    result: React.ReactNode;
    delay: number;
  }> = ({ top, memo, result, delay }) => (
    <div
      style={{
        position: "absolute",
        left: 110,
        right: 110,
        top,
        height: 104,
        display: "flex",
        alignItems: "center",
      }}
    >
      <Rise at={tAi - 20 + delay} y={20} style={{ width: 780 }}>
        <div style={{ fontSize: 44, fontWeight: 700, letterSpacing: -1 }}>{memo}</div>
      </Rise>
      <div
        style={{
          width: 110,
          textAlign: "center",
          fontSize: 44,
          color: C.blue,
          opacity: prog(frame, tCode + delay, 12),
        }}
      >
        →
      </div>
      <div
        style={{
          flex: 1,
          opacity: prog(frame, tCode + 6 + delay, 14),
          transform: `translateX(${(1 - prog(frame, tCode + 6 + delay, 14)) * 30}px)`,
          display: "flex",
          gap: 12,
          alignItems: "center",
          flexWrap: "wrap",
        }}
      >
        {result}
      </div>
    </div>
  );

  return (
    <Shell id="s06" chapter="04 · 나누기" accent={C.mint}>
      <Heading
        step="STEP 2 · judge_items"
        accent={C.mint}
        title={
          <>
            AI는 <span style={{ color: C.yellow }}>표현만</span>, 판정은{" "}
            <span style={{ color: C.mint }}>코드가</span>
          </>
        }
      />
      <div
        style={{
          position: "absolute",
          left: 110,
          top: 322,
          width: 780,
          display: "flex",
          opacity: prog(frame, tAi - 24, 14),
        }}
      >
        <Chip color={C.yellow} size={22}>
          AI · 문장에서 표현 찾기
        </Chip>
      </div>
      <div style={{ position: "absolute", left: 1000, top: 322, opacity: code }}>
        <Chip color={C.mint} size={22}>
          서버 코드 · 분류와 날짜 계산
        </Chip>
      </div>

      <Row
        top={392}
        delay={0}
        memo={
          <>
            <Mark color={C.yellow} tag="date_expr" start={tAi}>
              10/25
            </Mark>{" "}
            성수 디올 팝업 종료 전 방문
          </>
        }
        result={
          <>
            <Chip color={C.text} size={26} mono>
              {past.date} ({weekdayOf(past.date)})
            </Chip>
            <Chip color={C.coral} size={26} mono>
              D{past.d_day > 0 ? "-" : "+"}
              {Math.abs(past.d_day)}
            </Chip>
            <Chip color={C.mute} size={26}>
              {past.status}
            </Chip>
          </>
        }
      />
      <Row
        top={506}
        delay={36}
        memo={
          <>
            <Mark color={C.mint} tag="place_name" start={tAi + 50}>
              성수 어니언 카페
            </Mark>{" "}
            빵 맛집
          </>
        }
        result={
          <>
            <Chip color={C.text} size={26}>
              장소
            </Chip>
            <Chip color={C.yellow} size={26}>
              {onion.days_old}일째 보관
            </Chip>
            <Chip color={C.mute} size={26}>
              같은 가게 {onion.duplicate_count}번 저장 → 병합
            </Chip>
          </>
        }
      />

      <div
        style={{
          position: "absolute",
          left: 110,
          right: 110,
          top: 640,
          display: "flex",
          gap: 30,
        }}
      >
        <Bucket
          start={tB + 26}
          color={C.mint}
          icon={<IconPin size={36} color={C.mint} />}
          label="장소"
          n={s.places_count}
          unit="곳"
          sub={`메모 ${memoCount}건 (중복 병합)`}
          dots={s.places_count}
        />
        <Bucket
          start={tB + 78}
          color={C.yellow}
          icon={<IconCal size={36} color={C.yellow} />}
          label="일정"
          n={s.schedules_count}
          unit="건"
          sub="날짜가 확정된 메모"
          dots={s.schedules_count}
        />
        <Bucket
          start={tB + 126}
          color={C.blue}
          icon={<IconDoc size={36} color={C.blue} />}
          label="기타"
          n={s.others_count}
          unit="건"
          sub="쇼핑·메모·확인 필요 포함"
          dots={s.others_count}
        />
      </div>
    </Shell>
  );
};
