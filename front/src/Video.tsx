import React from "react";
import { linearTiming, TransitionSeries } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { Audio } from "@remotion/media";
import {
  AbsoluteFill,
  interpolate,
  staticFile,
  useCurrentFrame,
} from "remotion";
import { S01Hook } from "./scenes/S01Hook";
import { S02Problem } from "./scenes/S02Problem";
import { S03Title } from "./scenes/S03Title";
import { S04Arch } from "./scenes/S04Arch";
import { S05Parse } from "./scenes/S05Parse";
import { S06Judge } from "./scenes/S06Judge";
import { S07Check } from "./scenes/S07Check";
import { S08Board } from "./scenes/S08Board";
import { S09Forgot } from "./scenes/S09Forgot";
import { S10Calendar } from "./scenes/S10Calendar";
import { S11Trust } from "./scenes/S11Trust";
import { S12Safety } from "./scenes/S12Safety";
import { S13Outro } from "./scenes/S13Outro";
import { C } from "./theme";
import {
  sceneFrames,
  SceneId,
  SCENE_IDS,
  TOTAL_FRAMES,
  TRANSITION,
} from "./timing";

export const SCENES: Record<SceneId, React.FC> = {
  s01: S01Hook,
  s02: S02Problem,
  s03: S03Title,
  s04: S04Arch,
  s05: S05Parse,
  s06: S06Judge,
  s07: S07Check,
  s08: S08Board,
  s09: S09Forgot,
  s10: S10Calendar,
  s11: S11Trust,
  s12: S12Safety,
  s13: S13Outro,
};

const Progress: React.FC = () => {
  const frame = useCurrentFrame();
  const w = interpolate(frame, [0, TOTAL_FRAMES - 1], [0, 100]);
  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        bottom: 0,
        height: 6,
        width: `${w}%`,
        background: `linear-gradient(90deg, ${C.blue}, ${C.mint})`,
        opacity: 0.85,
      }}
    />
  );
};

/** 배경음 크기 (0이면 끔). 배경음은 tools/pad.py로 직접 합성한 음원입니다. */
const MUSIC_VOLUME = 0.09;

export const Video: React.FC = () => {
  const frame = useCurrentFrame();
  const fadeIn = interpolate(frame, [0, 12], [0, 1], {
    extrapolateRight: "clamp",
  });
  const fadeOut = interpolate(
    frame,
    [TOTAL_FRAMES - 18, TOTAL_FRAMES - 1],
    [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" },
  );
  return (
    <AbsoluteFill style={{ backgroundColor: C.bg }}>
      <AbsoluteFill style={{ opacity: Math.min(fadeIn, fadeOut) }}>
        <TransitionSeries>
          {SCENE_IDS.flatMap((id, i) => {
            const Scene = SCENES[id];
            const parts = [
              <TransitionSeries.Sequence
                key={id}
                durationInFrames={sceneFrames(id)}
              >
                <Scene />
              </TransitionSeries.Sequence>,
            ];
            if (i < SCENE_IDS.length - 1) {
              parts.push(
                <TransitionSeries.Transition
                  key={`${id}-t`}
                  presentation={fade()}
                  timing={linearTiming({ durationInFrames: TRANSITION })}
                />,
              );
            }
            return parts;
          })}
        </TransitionSeries>
        <Progress />
      </AbsoluteFill>
      {MUSIC_VOLUME > 0 ? (
        <Audio src={staticFile("music/pad.mp3")} volume={MUSIC_VOLUME} />
      ) : null}
    </AbsoluteFill>
  );
};
