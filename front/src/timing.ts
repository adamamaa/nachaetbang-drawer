import voRaw from "./data/vo.json";
import { FPS } from "./theme";

export type Cue = { t: number; d: number; text: string };
export type Vo = { sec: number; text: string; cues: Cue[] };
export const VO = voRaw as Record<string, Vo>;

export const SCENE_IDS = [
  "s01",
  "s02",
  "s03",
  "s04",
  "s05",
  "s06",
  "s07",
  "s08",
  "s09",
  "s10",
  "s11",
  "s12",
  "s13",
] as const;
export type SceneId = (typeof SCENE_IDS)[number];

/** 장면이 시작되고 내레이션이 나오기까지의 여유(프레임) */
export const VO_START = 20;
/** 내레이션이 끝난 뒤 화면을 유지하는 여유(프레임) */
export const VO_TAIL = 34;
/** 장면 사이 겹침(페이드) 길이 */
export const TRANSITION = 16;

export const sceneFrames = (id: SceneId) =>
  VO_START + Math.ceil(VO[id].sec * FPS) + VO_TAIL;

export const TOTAL_FRAMES =
  SCENE_IDS.reduce((a, id) => a + sceneFrames(id), 0) -
  TRANSITION * (SCENE_IDS.length - 1);

/** 내레이션 기준 시각(초)을 장면 안의 프레임으로 바꿉니다. */
export const at = (sec: number) => Math.round(VO_START + sec * FPS);

/** 긴 자막 문장을 쉼표·마침표 기준으로 나눠 화면에 한 줄씩 보이게 합니다. */
export const subtitleChunks = (id: SceneId) => {
  const out: { from: number; to: number; text: string }[] = [];
  for (const cue of VO[id].cues) {
    const parts = cue.text
      .split(/(?<=[,.])\s+/)
      .map((p) => p.trim())
      .filter(Boolean);
    const groups: string[] = [];
    for (const p of parts) {
      const last = groups[groups.length - 1];
      if (last !== undefined && (last + " " + p).length <= 30) {
        groups[groups.length - 1] = last + " " + p;
      } else {
        groups.push(p);
      }
    }
    const total = groups.reduce((a, g) => a + g.length, 0);
    let t = cue.t;
    for (const g of groups) {
      const d = (cue.d * g.length) / total;
      out.push({ from: at(t), to: at(t + d), text: g });
      t += d;
    }
  }
  return out;
};
