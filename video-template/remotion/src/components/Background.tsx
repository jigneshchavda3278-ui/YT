import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { noise2D } from "@remotion/noise";
import { Mood } from "../types";

const MOOD_PALETTES: Record<
  Mood,
  {
    top: string;
    mid: string;
    bottom: string;
    glow: string;
    hillBack: string;
    hillFront: string;
    particle: string;
    mist: string;
  }
> = {
  day: {
    top: "#331e0d",
    mid: "#613815",
    bottom: "#261408",
    glow: "rgba(255, 198, 92, 0.34)",
    hillBack: "#2e1a0b",
    hillFront: "#1f1005",
    particle: "#ffe099",
    mist: "rgba(255, 215, 145, 0.10)",
  },
  dawn: {
    top: "#3a1b0c",
    mid: "#733414",
    bottom: "#241007",
    glow: "rgba(255, 165, 72, 0.38)",
    hillBack: "#2d150a",
    hillFront: "#1c0b04",
    particle: "#ffbe6b",
    mist: "rgba(255, 185, 110, 0.12)",
  },
  dusk: {
    top: "#26130d",
    mid: "#4f2015",
    bottom: "#190b06",
    glow: "rgba(225, 125, 65, 0.28)",
    hillBack: "#21100a",
    hillFront: "#150805",
    particle: "#f5aa5e",
    mist: "rgba(240, 145, 95, 0.10)",
  },
  night: {
    top: "#101426",
    mid: "#1f1828",
    bottom: "#120b09",
    glow: "rgba(94, 224, 200, 0.20)",
    hillBack: "#15121d",
    hillFront: "#0d0808",
    particle: "#8ef0dc",
    mist: "rgba(139, 196, 181, 0.09)",
  },
  battle: {
    top: "#2d1208",
    mid: "#59190b",
    bottom: "#1a0904",
    glow: "rgba(245, 108, 42, 0.36)",
    hillBack: "#260f07",
    hillFront: "#160703",
    particle: "#ff9b42",
    mist: "rgba(255, 120, 60, 0.11)",
  },
  fire: {
    top: "#3b1106",
    mid: "#782008",
    bottom: "#210904",
    glow: "rgba(255, 115, 25, 0.45)",
    hillBack: "#2e0d05",
    hillFront: "#1a0602",
    particle: "#ff8533",
    mist: "rgba(255, 130, 55, 0.14)",
  },
};

export const Particles: React.FC<{ color: string; count?: number; rise?: boolean }> = ({
  color,
  count = 34,
  rise = false,
}) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();

  const dots = React.useMemo(() => {
    return Array.from({ length: count }).map((_, i) => ({
      id: i,
      baseX: ((i * 197 + 53) % 100) / 100,
      baseY: ((i * 313 + 29) % 100) / 100,
      size: 2.2 + (i % 5) * 1.3,
      speed: 0.01 + (i % 5) * 0.004,
      alpha: 0.3 + (i % 4) * 0.16,
    }));
  }, [count]);

  return (
    <svg
      width={width}
      height={height}
      style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
    >
      {dots.map((d) => {
        const nx = noise2D("x" + d.id, frame * d.speed, d.id * 0.3);
        const ny = noise2D("y" + d.id, frame * d.speed, d.id * 0.7);
        const x = (d.baseX * width + nx * 85 + width) % width;
        const driftY = rise ? -frame * (1.8 + (d.id % 3) * 0.8) : -frame * 0.4;
        const y = (d.baseY * height + ny * 65 + driftY + height * 10) % height;
        const twinkle = 0.55 + 0.45 * Math.sin(frame * 0.1 + d.id);
        return (
          <circle
            key={d.id}
            cx={x}
            cy={y}
            r={d.size}
            fill={color}
            opacity={d.alpha * twinkle}
          />
        );
      })}
    </svg>
  );
};

export const Background: React.FC<{ mood: Mood }> = ({ mood }) => {
  const frame = useCurrentFrame();
  const palette = MOOD_PALETTES[mood] || MOOD_PALETTES.dusk;
  const pulse = 1 + 0.08 * Math.sin(frame * 0.08);
  const glowShiftY = Math.sin(frame * 0.05) * 28;

  // Parallax cloud / mist horizontal drift
  const mistShift1 = (frame * 1.4) % 1080;
  const mistShift2 = (frame * -0.9 + 1080) % 1080;
  // Subtle parallax mountain sway
  const hillBackX = Math.sin(frame * 0.025) * 16;
  const hillFrontX = Math.cos(frame * 0.025) * 24;
  // Light beam sway for dawn / day
  const beamAngle = -14 + Math.sin(frame * 0.03) * 4;

  return (
    <AbsoluteFill
      style={{
        background: `linear-gradient(180deg, ${palette.top} 0%, ${palette.mid} 48%, ${palette.bottom} 100%)`,
      }}
    >
      {/* Animated twinkling stars in night/dusk */}
      {(mood === "night" || mood === "dusk") && (
        <svg width="1080" height="1920" style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>
          {Array.from({ length: 28 }).map((_, i) => {
            const sx = (i * 173 + 45) % 1040 + 20;
            const sy = (i * 227 + 90) % 850 + 60;
            const tw = 0.25 + 0.75 * Math.abs(Math.sin(frame * 0.06 + i * 0.9));
            return <circle key={i} cx={sx} cy={sy} r={1.8 + (i % 3)} fill="#fff6d6" opacity={tw * 0.65} />;
          })}
        </svg>
      )}

      {/* Animated diagonal divine light beams in dawn / day */}
      {(mood === "dawn" || mood === "day") && (
        <svg width="1080" height="1920" style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>
          <g transform={`translate(540, 0) rotate(${beamAngle})`} opacity={0.18 + 0.06 * Math.sin(frame * 0.07)}>
            <polygon points="-240,0 -90,0 120,1600 -180,1600" fill="#ffd97d" />
            <polygon points="80,0 220,0 440,1600 180,1600" fill="#ffe7a3" />
          </g>
        </svg>
      )}

      {/* Pulsing & drifting radial cosmic glow */}
      <div
        style={{
          position: "absolute",
          left: "50%",
          top: `calc(52% + ${glowShiftY}px)`,
          width: 980 * pulse,
          height: 980 * pulse,
          transform: "translate(-50%, -50%)",
          borderRadius: "50%",
          background: `radial-gradient(circle, ${palette.glow} 0%, rgba(0,0,0,0) 70%)`,
        }}
      />

      {/* Animated drifting mist / cloud waves */}
      <svg
        width="1080"
        height="1920"
        viewBox="0 0 1080 1920"
        style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
      >
        <g transform={`translate(${mistShift1 - 1080}, 0)`}>
          <ellipse cx={300} cy={920} rx={420} ry={75} fill={palette.mist} />
          <ellipse cx={840} cy={980} rx={360} ry={65} fill={palette.mist} />
          <ellipse cx={1380} cy={920} rx={420} ry={75} fill={palette.mist} />
          <ellipse cx={1920} cy={980} rx={360} ry={65} fill={palette.mist} />
        </g>
        <g transform={`translate(${mistShift2 - 1080}, 0)`}>
          <ellipse cx={260} cy={1120} rx={460} ry={85} fill={palette.mist} />
          <ellipse cx={880} cy={1180} rx={400} ry={70} fill={palette.mist} />
          <ellipse cx={1340} cy={1120} rx={460} ry={85} fill={palette.mist} />
          <ellipse cx={1960} cy={1180} rx={400} ry={70} fill={palette.mist} />
        </g>
      </svg>

      {/* Parallax layered mountain silhouettes */}
      <svg
        width="1080"
        height="1920"
        viewBox="0 0 1080 1920"
        style={{ position: "absolute", inset: 0 }}
      >
        <g transform={`translate(${hillBackX}, 0)`}>
          <path
            d="M-80,1320 L140,1170 L320,1265 L540,1085 L760,1245 L930,1155 L1160,1285 L1160,1920 L-80,1920 Z"
            fill={palette.hillBack}
            opacity={0.78}
          />
        </g>
        <g transform={`translate(${hillFrontX}, 0)`}>
          <path
            d="M-80,1410 L200,1300 L420,1390 L650,1275 L890,1375 L1160,1315 L1160,1920 L-80,1920 Z"
            fill={palette.hillFront}
            opacity={0.94}
          />
        </g>
        {/* Ground floor */}
        <rect x="0" y="1435" width="1080" height="485" fill="#150904" />
        <line
          x1="0"
          y1="1435"
          x2="1080"
          y2="1435"
          stroke="rgba(212, 162, 76, 0.28)"
          strokeWidth="2.5"
        />
      </svg>

      {/* Animated dust / ember particles */}
      <Particles color={palette.particle} count={36} rise={mood === "fire" || mood === "battle"} />

      {/* Subtle warm vignette */}
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(ellipse at center, rgba(0,0,0,0) 44%, rgba(10,4,1,0.74) 100%)",
          pointerEvents: "none",
        }}
      />
    </AbsoluteFill>
  );
};
