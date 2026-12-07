import React from "react";
import { useCurrentFrame } from "remotion";

export const Strings: React.FC<{ targets?: number[] }> = ({
  targets = [390, 540, 690],
}) => {
  const frame = useCurrentFrame();

  return (
    <svg
      width="1080"
      height="1920"
      viewBox="0 0 1080 1920"
      style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
    >
      {targets.map((tx, idx) => {
        const sway = Math.sin(frame * 0.06 + idx * 1.3) * 10;
        const endY = 920 + (idx % 2) * 40;
        return (
          <g key={idx}>
            <line
              x1={tx}
              y1={0}
              x2={tx + sway}
              y2={endY}
              stroke="rgba(245, 224, 175, 0.48)"
              strokeWidth={2}
              strokeDasharray="6 4"
            />
            <circle cx={tx + sway} cy={endY} r={4.5} fill="#f4c452" opacity={0.75} />
          </g>
        );
      })}
    </svg>
  );
};
