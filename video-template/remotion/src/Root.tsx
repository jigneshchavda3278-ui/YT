import React from "react";
import { Composition, Still } from "remotion";
import manifestJson from "../../manifest.example.json";
import { ManifestData } from "./types";
import { MainVideo } from "./MainVideo";
import { SceneView } from "./components/SceneView";
import { Thumbnail1, Thumbnail2 } from "./Thumbnail";

const manifest = manifestJson as ManifestData;
const totalFrames =
  manifest.total_frames ||
  manifest.scenes.reduce((acc, s) => acc + (s.duration_frames || Math.round(s.duration * manifest.fps)), 0);

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="MainVideo"
        component={MainVideo}
        durationInFrames={totalFrames}
        fps={manifest.fps}
        width={manifest.width}
        height={manifest.height}
        defaultProps={{ manifest }}
      />
      {manifest.scenes.map((scene, idx) => (
        <Composition
          key={scene.id}
          id={scene.id.replace(/_/g, "-")}
          component={SceneView}
          durationInFrames={scene.duration_frames || Math.round(scene.duration * manifest.fps)}
          fps={manifest.fps}
          width={manifest.width}
          height={manifest.height}
          defaultProps={{ scene, isFirst: idx === 0 }}
        />
      ))}
      <Still id="Thumbnail1" component={Thumbnail1} width={1080} height={1920} />
      <Still id="Thumbnail2" component={Thumbnail2} width={1080} height={1920} />
    </>
  );
};
