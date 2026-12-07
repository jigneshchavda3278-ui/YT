import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { ensureNotoSansDevanagariLoaded } from "../fonts";
import { SceneData } from "../types";
import { Background } from "./Background";
import { Character } from "./Character";
import { ScenePropsLayer } from "./Props";
import { Strings } from "./Strings";
import { TitleCard } from "./TitleCard";
import { TypewriterText } from "./TypewriterText";

const fontFamily = ensureNotoSansDevanagariLoaded();

export const SceneView: React.FC<{ scene: SceneData; isFirst?: boolean }> = ({
  scene,
  isFirst = false,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const isHook = scene.phase === "hook";

  const fadeOpacity =
    isHook || isFirst
      ? 1
      : interpolate(
          frame,
          [0, 10, Math.max(11, durationInFrames - 8), durationInFrames],
          [0.15, 1, 1, 0.25],
          { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
        );

  let camScale = 1;
  let camX = 0;
  let camY = 0;

  if (scene.camera === "zoom_in") {
    camScale = interpolate(frame, [0, durationInFrames], [1.0, 1.07]);
  } else if (scene.camera === "zoom_out") {
    camScale = interpolate(frame, [0, durationInFrames], [1.07, 1.0]);
  } else if (scene.camera === "pan_up") {
    camScale = 1.05;
    camY = interpolate(frame, [0, durationInFrames], [18, -18]);
  } else if (scene.camera === "pan_left") {
    camScale = 1.05;
    camX = interpolate(frame, [0, durationInFrames], [20, -20]);
  } else if (scene.camera === "pan_right") {
    camScale = 1.05;
    camX = interpolate(frame, [0, durationInFrames], [-20, 20]);
  }

  const charCount = scene.characters.length;

  return (
    <AbsoluteFill style={{ backgroundColor: "#140904", opacity: fadeOpacity }}>
      <AbsoluteFill
        style={{
          transform: `translate(${camX}px, ${camY}px) scale(${camScale})`,
          transformOrigin: "center 55%",
        }}
      >
        <Background mood={scene.background_mood} />
        <ScenePropsLayer prop={scene.prop} />

        <svg
          width="1080"
          height="1920"
          viewBox="0 0 1080 1920"
          style={{ position: "absolute", inset: 0 }}
        >
          {scene.characters.map((ch, idx) => {
            let cx = 540;
            let cy = 1150;
            let sc = 1.3;
            let flip = false;

            if (charCount === 2) {
              cx = ch.side === "left" ? 295 : 785;
              cy = 1180;
              sc = 1.06;
              flip = ch.side === "right";
            } else if (charCount >= 3) {
              cx = ch.side === "left" ? 225 : ch.side === "right" ? 855 : 540;
              cy = 1215;
              sc = 0.88;
              flip = ch.side === "right";
            }

            return (
              <Character
                key={`${ch.name}-${idx}`}
                name={ch.name}
                pose={ch.pose}
                expression={ch.expression}
                glow={ch.glow}
                x={cx}
                y={cy}
                flip={flip}
                scaleOverride={sc}
              />
            );
          })}
        </svg>

        {scene.strings && <Strings />}
      </AbsoluteFill>

      {scene.location_label ? (
        <div
          style={{
            position: "absolute",
            top: 158,
            left: 0,
            right: 0,
            display: "flex",
            justifyContent: "center",
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              fontFamily,
              fontWeight: 700,
              fontSize: 24,
              color: "#ffd98e",
              background: "rgba(38, 17, 7, 0.85)",
              border: "1.5px solid rgba(212, 162, 76, 0.55)",
              padding: "4px 20px",
              borderRadius: 999,
            }}
          >
            {scene.location_label}
          </div>
        </div>
      ) : null}

      <TypewriterText
        narration={scene.narration}
        wordTimings={scene.word_timings}
        highlightWords={scene.highlight_words}
        isHook={isHook}
      />

      <TitleCard data={scene.title_card} isHook={isHook} />
    </AbsoluteFill>
  );
};
