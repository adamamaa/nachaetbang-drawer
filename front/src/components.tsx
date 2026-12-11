import React from "react";
import { Audio } from "@remotion/media";
import {
  AbsoluteFill,
  Easing,
  interpolate,
  Sequence,
  staticFile,
  useCurrentFrame,
} from "remotion";
import { C, FONT, MONO } from "./theme";
import { SceneId, subtitleChunks, VO_START } from "./timing";

const clamp = {
  extrapolateLeft: "clamp",
  extrapolateRight: "clamp",
} as const;

/** start 프레임부터 dur 프레임 동안 0→1로 부드럽게 변하는 값 */
export const prog = (frame: number, start: number, dur = 18) =>
  interpolate(frame, [start, start + dur], [0, 1], {
    ...clamp,
    easing: Easing.out(Easing.cubic),
  });

export const progIO = (frame: number, start: number, dur = 24) =>
  interpolate(frame, [start, start + dur], [0, 1], {
    ...clamp,
    easing: Easing.inOut(Easing.cubic),
  });

export const pop = (frame: number, start: number, dur = 20) =>
  interpolate(frame, [start, start + dur], [0, 1], {
    ...clamp,
    easing: Easing.out(Easing.back(1.6)),
  });

export const Rise: React.FC<{
  at: number;
  dur?: number;
  y?: number;
  x?: number;
  style?: React.CSSProperties;
  children: React.ReactNode;
}> = ({ at, dur = 18, y = 30, x = 0, style, children }) => {
  const frame = useCurrentFrame();
  const p = prog(frame, at, dur);
  return (
    <div
      style={{
        opacity: p,
        transform: `translate(${(1 - p) * x}px, ${(1 - p) * y}px)`,
        ...style,
      }}
    >
      {children}
    </div>
  );
};

export const Bg: React.FC<{ accent?: string }> = ({ accent = C.blue }) => {
  const frame = useCurrentFrame();
  const dx = Math.sin(frame / 90) * 60;
  const dy = Math.cos(frame / 120) * 40;
  return (
    <AbsoluteFill style={{ backgroundColor: C.bg }}>
      <AbsoluteFill
        style={{
          background: `radial-gradient(900px 620px at ${78 + dx / 30}% ${
            14 + dy / 30
          }%, ${accent}26, transparent 70%), radial-gradient(800px 600px at ${
            10 - dx / 40
          }% ${92 - dy / 40}%, ${C.violet}1c, transparent 70%)`,
        }}
      />
      <AbsoluteFill
        style={{
          backgroundImage: `linear-gradient(${C.line}55 1px, transparent 1px), linear-gradient(90deg, ${C.line}55 1px, transparent 1px)`,
          backgroundSize: "64px 64px",
          backgroundPosition: `${-(frame * 0.15) % 64}px ${
            -(frame * 0.1) % 64
          }px`,
          opacity: 0.35,
          maskImage:
            "radial-gradient(ellipse at 50% 45%, black 20%, transparent 78%)",
          WebkitMaskImage:
            "radial-gradient(ellipse at 50% 45%, black 20%, transparent 78%)",
        }}
      />
    </AbsoluteFill>
  );
};

const Subtitles: React.FC<{ id: SceneId }> = ({ id }) => {
  const frame = useCurrentFrame();
  const chunks = React.useMemo(() => subtitleChunks(id), [id]);
  const cur = chunks.find((c) => frame >= c.from && frame < c.to + 4);
  if (!cur) return null;
  const o = Math.min(prog(frame, cur.from, 5), 1 - prog(frame, cur.to, 4));
  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: 54,
        display: "flex",
        justifyContent: "center",
        opacity: o,
      }}
    >
      <div
        style={{
          fontFamily: FONT,
          fontWeight: 600,
          fontSize: 38,
          color: C.text,
          padding: "14px 34px",
          borderRadius: 18,
          backgroundColor: "#050814cc",
          border: `1px solid ${C.line}`,
          letterSpacing: -0.4,
        }}
      >
        {cur.text}
      </div>
    </div>
  );
};

/** 모든 장면의 공통 틀: 배경, 상단 표시줄, 자막, 내레이션 */
export const Shell: React.FC<{
  id: SceneId;
  chapter: string;
  accent?: string;
  note?: string;
  children: React.ReactNode;
}> = ({ id, chapter, accent = C.blue, note, children }) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ fontFamily: FONT, color: C.text }}>
      <Bg accent={accent} />
      <div
        style={{
          position: "absolute",
          top: 44,
          left: 72,
          right: 72,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          opacity: prog(frame, 4, 14) * 0.95,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <div
            style={{
              width: 14,
              height: 14,
              borderRadius: 4,
              backgroundColor: accent,
            }}
          />
          <div style={{ fontSize: 26, fontWeight: 700, letterSpacing: -0.3 }}>
            나챗방 서랍 비서
          </div>
        </div>
        <div
          style={{
            fontFamily: MONO,
            fontSize: 22,
            color: C.mute,
            letterSpacing: 1,
          }}
        >
          {chapter}
        </div>
      </div>
      {children}
      {note ? (
        <div
          style={{
            position: "absolute",
            left: 72,
            bottom: 150,
            fontSize: 22,
            color: C.dim,
            opacity: prog(frame, 30, 20),
          }}
        >
          {note}
        </div>
      ) : null}
      <Subtitles id={id} />
      <Sequence from={VO_START} layout="none">
        <Audio src={staticFile(`vo/${id}.mp3`)} />
      </Sequence>
    </AbsoluteFill>
  );
};

/** 장면 제목(작은 단계 표시 + 큰 제목) */
export const Heading: React.FC<{
  step?: string;
  title: React.ReactNode;
  accent?: string;
  at?: number;
  top?: number;
}> = ({ step, title, accent = C.blue, at: start = 6, top = 118 }) => {
  return (
    <div style={{ position: "absolute", left: 110, right: 110, top }}>
      {step ? (
        <Rise at={start} y={16}>
          <div
            style={{
              display: "inline-block",
              fontFamily: MONO,
              fontWeight: 700,
              fontSize: 24,
              letterSpacing: 2,
              color: accent,
              padding: "8px 18px",
              border: `1.5px solid ${accent}77`,
              borderRadius: 999,
              backgroundColor: `${accent}14`,
            }}
          >
            {step}
          </div>
        </Rise>
      ) : null}
      <Rise at={start + 5} y={24}>
        <div
          style={{
            marginTop: step ? 20 : 0,
            fontSize: 72,
            fontWeight: 800,
            letterSpacing: -2,
            lineHeight: 1.15,
          }}
        >
          {title}
        </div>
      </Rise>
    </div>
  );
};

export const Card: React.FC<{
  style?: React.CSSProperties;
  accent?: string;
  children: React.ReactNode;
}> = ({ style, accent, children }) => (
  <div
    style={{
      backgroundColor: C.card,
      border: `1.5px solid ${accent ? accent + "88" : C.line}`,
      borderRadius: 28,
      boxShadow: accent
        ? `0 20px 60px ${accent}1f, 0 2px 0 #ffffff0a inset`
        : "0 20px 60px #00000055, 0 2px 0 #ffffff0a inset",
      ...style,
    }}
  >
    {children}
  </div>
);

export const Chip: React.FC<{
  color?: string;
  mono?: boolean;
  size?: number;
  style?: React.CSSProperties;
  children: React.ReactNode;
}> = ({ color = C.mint, mono, size = 26, style, children }) => (
  <span
    style={{
      display: "inline-flex",
      alignItems: "center",
      gap: 10,
      fontFamily: mono ? MONO : FONT,
      fontWeight: 700,
      fontSize: size,
      color,
      padding: `${size * 0.3}px ${size * 0.62}px`,
      borderRadius: 999,
      border: `1.5px solid ${color}66`,
      backgroundColor: `${color}16`,
      whiteSpace: "nowrap",
      ...style,
    }}
  >
    {children}
  </span>
);

export const Counter: React.FC<{
  to: number;
  at: number;
  dur?: number;
  decimals?: number;
}> = ({ to, at: start, dur = 28, decimals = 0 }) => {
  const frame = useCurrentFrame();
  const v = prog(frame, start, dur) * to;
  return <>{v.toFixed(decimals)}</>;
};

/** 코드 창 모양의 카드 */
export const CodeWindow: React.FC<{
  title: string;
  style?: React.CSSProperties;
  accent?: string;
  children: React.ReactNode;
}> = ({ title, style, accent, children }) => (
  <Card
    accent={accent}
    style={{ overflow: "hidden", backgroundColor: "#0D1328", ...style }}
  >
    <div
      style={{
        height: 58,
        display: "flex",
        alignItems: "center",
        gap: 10,
        padding: "0 24px",
        borderBottom: `1.5px solid ${C.line}`,
        backgroundColor: "#111936",
      }}
    >
      {[C.coral, C.yellow, C.mint].map((c) => (
        <div
          key={c}
          style={{
            width: 14,
            height: 14,
            borderRadius: 7,
            backgroundColor: c,
            opacity: 0.85,
          }}
        />
      ))}
      <div
        style={{
          marginLeft: 14,
          fontFamily: MONO,
          fontSize: 22,
          color: C.mute,
        }}
      >
        {title}
      </div>
    </div>
    <div style={{ position: "relative", height: "calc(100% - 58px)" }}>
      {children}
    </div>
  </Card>
);

type IconProps = { size?: number; color?: string };
const svg = (
  size: number,
  color: string,
  children: React.ReactNode,
): React.ReactElement => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    stroke={color}
    strokeWidth={1.9}
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    {children}
  </svg>
);
export const IconPin: React.FC<IconProps> = ({ size = 32, color = C.text }) =>
  svg(
    size,
    color,
    <>
      <path d="M12 21s7-6.1 7-11.5A7 7 0 0 0 5 9.5C5 14.9 12 21 12 21z" />
      <circle cx="12" cy="9.5" r="2.6" />
    </>,
  );
export const IconCal: React.FC<IconProps> = ({ size = 32, color = C.text }) =>
  svg(
    size,
    color,
    <>
      <rect x="3.5" y="5" width="17" height="15.5" rx="3" />
      <path d="M3.5 10h17M8 3v4M16 3v4" />
    </>,
  );
export const IconBell: React.FC<IconProps> = ({ size = 32, color = C.text }) =>
  svg(
    size,
    color,
    <>
      <path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 2h-15z" />
      <path d="M10 21h4" />
    </>,
  );
export const IconCheck: React.FC<IconProps> = ({
  size = 32,
  color = C.text,
}) => svg(size, color, <path d="M4.5 12.5l5 5 10-11" />);
export const IconLock: React.FC<IconProps> = ({ size = 32, color = C.text }) =>
  svg(
    size,
    color,
    <>
      <rect x="4.5" y="10.5" width="15" height="10" rx="2.5" />
      <path d="M8 10.5V8a4 4 0 0 1 8 0v2.5" />
    </>,
  );
export const IconEye: React.FC<IconProps> = ({ size = 32, color = C.text }) =>
  svg(
    size,
    color,
    <>
      <path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z" />
      <circle cx="12" cy="12" r="2.8" />
    </>,
  );
export const IconShield: React.FC<IconProps> = ({
  size = 32,
  color = C.text,
}) =>
  svg(
    size,
    color,
    <>
      <path d="M12 3l7.5 3v5.5c0 4.6-3.2 8-7.5 9.5-4.3-1.5-7.5-4.9-7.5-9.5V6z" />
      <path d="M8.5 12l2.5 2.5 4.5-5" />
    </>,
  );
export const IconDoc: React.FC<IconProps> = ({ size = 32, color = C.text }) =>
  svg(
    size,
    color,
    <>
      <path d="M6 3h8l4.5 4.5V21H6z" />
      <path d="M14 3v5h4.5M9 13h6M9 17h6" />
    </>,
  );
export const IconBot: React.FC<IconProps> = ({ size = 32, color = C.text }) =>
  svg(
    size,
    color,
    <>
      <rect x="4" y="8" width="16" height="11.5" rx="3.5" />
      <path d="M12 8V4.5M9 13.5v1.5M15 13.5v1.5" />
      <circle cx="12" cy="3.6" r="1" />
    </>,
  );
export const IconUser: React.FC<IconProps> = ({ size = 32, color = C.text }) =>
  svg(
    size,
    color,
    <>
      <circle cx="12" cy="8" r="3.8" />
      <path d="M4.5 20.5c1-4 4-6 7.5-6s6.5 2 7.5 6" />
    </>,
  );
export const IconLink: React.FC<IconProps> = ({ size = 32, color = C.text }) =>
  svg(
    size,
    color,
    <>
      <path d="M10 14a4.5 4.5 0 0 0 6.4 0l3-3a4.5 4.5 0 0 0-6.4-6.4l-1.2 1.2" />
      <path d="M14 10a4.5 4.5 0 0 0-6.4 0l-3 3a4.5 4.5 0 0 0 6.4 6.4l1.2-1.2" />
    </>,
  );
export const IconWarn: React.FC<IconProps> = ({ size = 32, color = C.text }) =>
  svg(
    size,
    color,
    <>
      <path d="M12 3.5l9.5 16.5h-19z" />
      <path d="M12 10v4.5M12 17.3v.2" />
    </>,
  );
export const IconBlock: React.FC<IconProps> = ({
  size = 32,
  color = C.text,
}) =>
  svg(
    size,
    color,
    <>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M6 6l12 12" />
    </>,
  );
