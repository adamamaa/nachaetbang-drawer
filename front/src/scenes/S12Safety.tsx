import React from "react";
import {
  Card,
  Chip,
  Heading,
  IconBlock,
  IconEye,
  IconPin,
  Rise,
  Shell,
} from "../components";
import { REAL } from "../data";
import { C, MONO } from "../theme";
import { at } from "../timing";

const Pillar: React.FC<{
  start: number;
  color: string;
  icon: React.ReactNode;
  title: React.ReactNode;
  lines: string[];
  code: string[];
}> = ({ start, color, icon, title, lines, code }) => (
  <Rise at={start} y={50} dur={22} style={{ flex: 1 }}>
    <Card accent={color} style={{ height: 530, padding: "36px 38px" }}>
      <div
        style={{
          width: 96,
          height: 96,
          borderRadius: 28,
          border: `1.5px solid ${color}66`,
          backgroundColor: `${color}16`,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        {icon}
      </div>
      <div
        style={{
          marginTop: 26,
          fontSize: 46,
          fontWeight: 800,
          letterSpacing: -1.4,
          lineHeight: 1.2,
        }}
      >
        {title}
      </div>
      <div style={{ marginTop: 16, minHeight: 92 }}>
        {lines.map((l) => (
          <div key={l} style={{ fontSize: 27, color: C.mute, lineHeight: 1.45 }}>
            {l}
          </div>
        ))}
      </div>
      <div
        style={{
          marginTop: 18,
          padding: "16px 20px",
          borderRadius: 16,
          backgroundColor: "#0D1328",
          border: `1px solid ${C.line}`,
          fontFamily: MONO,
          fontSize: 21,
          lineHeight: 1.55,
          color,
        }}
      >
        {code.map((c) => (
          <div key={c}>{c}</div>
        ))}
      </div>
    </Card>
  </Rise>
);

export const S12Safety: React.FC = () => {
  const n = REAL.tools.length;
  return (
    <Shell id="s12" chapter="10 · 안전" accent={C.violet}>
      <Heading
        step="SAFETY BY DESIGN"
        accent={C.violet}
        title={
          <>
            안전도 <span style={{ color: C.violet }}>설계에</span> 넣었습니다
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
          gap: 32,
        }}
      >
        <Pillar
          start={at(2.6)}
          color={C.mint}
          icon={<IconEye size={54} color={C.mint} />}
          title={
            <>
              읽기 전용 도구{" "}
              <span style={{ color: C.mint }}>
                {n}/{n}
              </span>
            </>
          }
          lines={["모든 도구에 읽기 전용 표시", "사용자 데이터를 바꾸지 않습니다"]}
          code={["readOnlyHint: true", "destructiveHint: false"]}
        />
        <Pillar
          start={at(5.9)}
          color={C.coral}
          icon={<IconBlock size={54} color={C.coral} />}
          title={
            <>
              내부 주소 링크 <span style={{ color: C.coral }}>차단</span>
            </>
          }
          lines={["공개 주소가 아니면 요청하지 않음", "http · https 기본 포트만 허용"]}
          code={[".local  .localhost  .internal", "ip_address(host).is_global"]}
        />
        <Pillar
          start={at(9.1)}
          color={C.yellow}
          icon={<IconPin size={54} color={C.yellow} />}
          title={
            <>
              지도는 <span style={{ color: C.yellow }}>공식 API</span>로만
            </>
          }
          lines={["지도 링크는 본문을 수집하지 않음", "장소 검색은 카카오 로컬 API"]}
          code={["find_place → Kakao Local API", "read_link → 지도 서비스 종류만"]}
        />
      </div>
      <Rise at={at(12.6)} y={14} style={{ position: "absolute", right: 110, top: 212 }}>
        <Chip color={C.mute} size={22}>
          mcp-server/server.py · dev_a_parser/link_reader.py
        </Chip>
      </Rise>
    </Shell>
  );
};
