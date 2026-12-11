import React from "react";
import { Composition } from "remotion";
import { FPS, H, W } from "./theme";
import { sceneFrames, SCENE_IDS, TOTAL_FRAMES } from "./timing";
import { SCENES, Video } from "./Video";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="NachaetbangDrawer"
        component={Video}
        durationInFrames={TOTAL_FRAMES}
        fps={FPS}
        width={W}
        height={H}
      />
      {SCENE_IDS.map((id) => (
        <Composition
          key={id}
          id={`scene-${id}`}
          component={SCENES[id]}
          durationInFrames={sceneFrames(id)}
          fps={FPS}
          width={W}
          height={H}
        />
      ))}
    </>
  );
};
