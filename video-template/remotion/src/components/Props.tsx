import React from "react";
import { useCurrentFrame } from "remotion";
import { ensureNotoSansDevanagariLoaded } from "../fonts";
import { Sun } from "./Sun";

const fontFamily = ensureNotoSansDevanagariLoaded();

export const ScenePropsLayer: React.FC<{ prop: string }> = ({ prop }) => {
  const frame = useCurrentFrame();

  if (!prop || prop === "none") return null;

  if (prop === "sun_aura") {
    return (
      <svg
        width="1080"
        height="1920"
        viewBox="0 0 1080 1920"
        style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
      >
        <Sun x={540} y={700} scale={1.15} />
      </svg>
    );
  }

  if (prop === "cosmic_rings") {
    const r1 = frame * 0.6;
    const r2 = -frame * 0.45;
    return (
      <svg
        width="1080"
        height="1920"
        viewBox="0 0 1080 1920"
        style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
      >
        <g transform="translate(540, 1040)">
          <g transform={`rotate(${r1})`}>
            <circle cx={0} cy={0} r={285} fill="none" stroke="#5ee0c8" strokeWidth={2.5} strokeDasharray="18 14" opacity={0.35} />
          </g>
          <g transform={`rotate(${r2})`}>
            <circle cx={0} cy={0} r={345} fill="none" stroke="#ffd25a" strokeWidth={2} strokeDasharray="10 18" opacity={0.3} />
          </g>
        </g>
      </svg>
    );
  }

  if (prop === "boon_aura") {
    const pulse = 1 + 0.1 * Math.sin(frame * 0.22);
    return (
      <svg
        width="1080"
        height="1920"
        viewBox="0 0 1080 1920"
        style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
      >
        <g transform={`translate(540, 1020) scale(${pulse})`}>
          <circle cx={0} cy={0} r={240} fill="none" stroke="#ffae38" strokeWidth={3.5} strokeDasharray="12 10" opacity={0.48} />
          <circle cx={0} cy={0} r={290} fill="none" stroke="#ff5e1a" strokeWidth={2} opacity={0.32} />
        </g>
      </svg>
    );
  }

  if (prop === "havan_fire" || prop === "fire_sparks") {
    const flicker = 1 + 0.1 * Math.sin(frame * 0.5);
    const sway = Math.sin(frame * 0.3) * 14;
    return (
      <svg
        width="1080"
        height="1920"
        viewBox="0 0 1080 1920"
        style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
      >
        {prop === "havan_fire" && (
          <polygon points="390,1435 690,1435 645,1375 435,1375" fill="#4a2612" stroke="#d4a24c" strokeWidth={3} />
        )}
        {[240, 420, 540, 660, 840].map((fx, i) => {
          const h = (130 + (i % 3) * 45) * flicker;
          const dx = sway * (i % 2 === 0 ? 1 : -1);
          return (
            <g key={i} transform={`translate(${fx}, 1410)`}>
              <path
                d={`M-48,0 Q-58,${-h * 0.55} ${dx},${-h} Q58,${-h * 0.55} 48,0 Z`}
                fill="#ff4d12"
                opacity={0.75}
              />
              <path
                d={`M-26,0 Q-30,${-h * 0.4} ${dx * 0.6},${-h * 0.72} Q30,${-h * 0.4} 26,0 Z`}
                fill="#ffd046"
                opacity={0.85}
              />
            </g>
          );
        })}
      </svg>
    );
  }

  if (prop === "vs_split") {
    const pulse = 1 + 0.07 * Math.sin(frame * 0.24);
    return (
      <svg
        width="1080"
        height="1920"
        viewBox="0 0 1080 1920"
        style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
      >
        <line
          x1={540}
          y1={560}
          x2={540}
          y2={1410}
          stroke="#f6c953"
          strokeWidth={4}
          strokeDasharray="14 10"
          opacity={0.72}
        />
        <g transform={`translate(540, 960) scale(${pulse})`}>
          <circle cx={0} cy={0} r={54} fill="#2b1206" stroke="#5ee0c8" strokeWidth={5} />
          <text
            x={0}
            y={14}
            textAnchor="middle"
            fill="#ffd25a"
            fontSize={42}
            fontWeight="bold"
            fontFamily={fontFamily}
          >
            VS
          </text>
        </g>
      </svg>
    );
  }

  if (prop === "scroll_frame") {
    const pulse = 0.55 + 0.25 * Math.sin(frame * 0.1);
    return (
      <svg
        width="1080"
        height="1920"
        viewBox="0 0 1080 1920"
        style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
      >
        <rect
          x={140}
          y={640}
          width={800}
          height={680}
          rx={28}
          fill="none"
          stroke="#5ee0c8"
          strokeWidth={2.5}
          strokeDasharray="10 14"
          opacity={pulse * 0.5}
        />
      </svg>
    );
  }

  return null;
};
