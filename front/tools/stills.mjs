// 장면별 정지 화면을 뽑아 레이아웃을 확인하는 스크립트
// 사용: node tools/stills.mjs [scene-id ...]  (예: node tools/stills.mjs s01 s05)
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition, openBrowser } from "@remotion/renderer";
import path from "node:path";

const want = process.argv.slice(2);
const fracs = (process.env.FRACS || "0.45,0.97").split(",").map(Number);
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts") });
const browser = await openBrowser("chrome");
const ids = ["s01","s02","s03","s04","s05","s06","s07","s08","s09","s10","s11","s12","s13"]
  .filter((i) => want.length === 0 || want.includes(i));
for (const id of ids) {
  const composition = await selectComposition({ serveUrl, id: `scene-${id}`, puppeteerInstance: browser });
  for (const f of fracs) {
    const frame = Math.min(composition.durationInFrames - 1, Math.round(composition.durationInFrames * f));
    const output = path.resolve(`out/chk/${id}_${String(Math.round(f * 100)).padStart(3, "0")}.jpg`);
    await renderStill({ composition, serveUrl, output, frame, imageFormat: "jpeg", jpegQuality: 80, puppeteerInstance: browser, scale: 0.6 });
    console.log(id, frame, "/", composition.durationInFrames);
  }
}
await browser.close({ silent: true });
