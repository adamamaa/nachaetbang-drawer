import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";

export const C = {
  bg: "#0B1020",
  bg2: "#121A38",
  card: "#141B31",
  card2: "#1A2340",
  line: "#25304F",
  text: "#F4F6FB",
  mute: "#8C95AD",
  dim: "#5A6482",
  yellow: "#FFD84D",
  mint: "#5EEAD4",
  coral: "#FF7A6B",
  blue: "#7AA2FF",
  violet: "#B79CFF",
};

export const FONT = "Pretendard";
const MONO_FAMILY = "JetBrains Mono";
/** 영문·숫자는 고정폭, 한글은 Pretendard로 표시 */
export const MONO = `"${MONO_FAMILY}", "${FONT}"`;
export const FPS = 30;
export const W = 1920;
export const H = 1080;

const weights: [string, string][] = [
  ["Regular", "400"],
  ["Medium", "500"],
  ["SemiBold", "600"],
  ["Bold", "700"],
  ["ExtraBold", "800"],
];
for (const [name, weight] of weights) {
  loadFont({
    family: FONT,
    url: staticFile(`fonts/Pretendard-${name}.woff2`),
    weight,
  });
}
loadFont({
  family: MONO_FAMILY,
  url: staticFile("fonts/JetBrainsMono-Regular.woff2"),
  weight: "400",
});
loadFont({
  family: MONO_FAMILY,
  url: staticFile("fonts/JetBrainsMono-Bold.woff2"),
  weight: "700",
});
