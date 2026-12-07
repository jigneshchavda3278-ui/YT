import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile } from "remotion";
import { ManifestData } from "./types";
import { SceneView } from "./components/SceneView";

export const MainVideo: React.FC<{ manifest: ManifestData }> = ({ manifest }) => {
  let cursor = 0;

  return (
    <AbsoluteFill style={{ backgroundColor: "#140904" }}>
      <Audio src={staticFile("audio/master_mix.wav")} />
      {manifest.scenes.map((scene, idx) => {
        const from = cursor;
        const durationInFrames = scene.duration_frames || Math.round(scene.duration * manifest.fps);
        cursor += durationInFrames;
        return (
          <Sequence key={scene.id} from={from} durationInFrames={durationInFrames}>
            <SceneView scene={scene} isFirst={idx === 0} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
