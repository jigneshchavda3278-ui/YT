import React from "react";
import { useCurrentFrame } from "remotion";

export const Sun: React.FC<{ x?: number; y?: number; scale?: number }> = ({
  x = 540,
  y = 660,
  scale = 1,
}) => {
  const frame = useCurrentFrame();
  const rot = frame * 0.55;
  const pulse = 1 + 0.05 * Math.sin(frame * 0.09);

  const rays = Array.from({ length: 16 }).map((_, i) => {
    const angle = (i * 360) / 16;
    const isLong = i % 2 === 0;
    const r1 = 108;
    const r2 = isLong ? 210 : 162;
    return { angle, r1, r2, width: isLong ? 10 : 6 };
  });

  return (
    <g transform={`translate(${x}, ${y}) scale(${scale * pulse})`}>
      <defs>
        <radialGradient id="sunGlowGrad" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#ffe885" stopOpacity="0.95" />
          <stop offset="50%" stopColor="#f59e0b" stopOpacity="0.45" />
          <stop offset="100%" stopColor="#f59e0b" stopOpacity="0" />
        </radialGradient>
      </defs>
      <circle cx={0} cy={0} r={240} fill="url(#sunGlowGrad)" />
      <g transform={`rotate(${rot})`}>
        {rays.map((r, i) => (
          <line
            key={i}
            x1={0}
            y1={-r.r1}
            x2={0}
            y2={-r.r2}
            stroke="#ffd466"
            strokeWidth={r.width}
            strokeLinecap="round"
            opacity={0.85}
            transform={`rotate(${r.angle})`}
          />
        ))}
      </g>
      <circle cx={0} cy={0} r={88} fill="#ffb72b" stroke="#ffe89c" strokeWidth={5} />
      <circle cx={0} cy={0} r={66} fill="#ffd55a" opacity={0.85} />
    </g>
  );
};
