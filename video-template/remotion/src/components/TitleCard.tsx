import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { ensureNotoSansDevanagariLoaded } from "../fonts";
import { TitleCardData } from "../types";

const fontFamily = ensureNotoSansDevanagariLoaded();

export const TitleCard: React.FC<{
  data: TitleCardData | null;
  isHook?: boolean;
}> = ({ data, isHook = false }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  if (!data) return null;

  const progress = isHook
    ? 1
    : spring({
        frame,
        fps,
        config: { damping: 14, stiffness: 120 },
      });

  const scale = interpolate(progress, [0, 1], [0.85, 1]);
  const opacity = isHook ? 1 : interpolate(frame, [0, 12], [0, 1], { extrapolateRight: "clamp" });

  return (
    <div
      style={{
        position: "absolute",
        top: isHook ? 175 : 425,
        left: 60,
        right: 60,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        textAlign: "center",
        transform: `scale(${scale})`,
        opacity,
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          fontFamily,
          fontWeight: 800,
          fontSize: isHook ? 76 : 62,
          lineHeight: 1.25,
          color: "#5ee0c8",
          textShadow: "0 4px 22px rgba(94, 224, 200, 0.45), 0 4px 10px rgba(0, 0, 0, 0.9)",
        }}
      >
        {data.title}
      </div>
      {data.subtitle ? (
        <div
          style={{
            fontFamily,
            fontWeight: 700,
            fontSize: isHook ? 34 : 32,
            lineHeight: 1.3,
            color: "#f7ecd5",
            marginTop: 6,
            padding: "4px 22px",
            borderRadius: 20,
            background: "rgba(35, 16, 6, 0.72)",
            border: "1.5px solid rgba(212, 162, 76, 0.5)",
          }}
        >
          {data.subtitle}
        </div>
      ) : null}
    </div>
  );
};
