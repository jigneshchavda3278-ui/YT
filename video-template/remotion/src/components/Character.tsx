import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { CharacterName, Expression } from "../types";

interface CharacterStyle {
  skin: string;
  dhoti: string;
  sash: string;
  crown: string;
  jewelry: string;
  scale: number;
}

const CHAR_STYLES: Record<CharacterName, CharacterStyle> = {
  bhasmasur: {
    skin: "#6e352c",
    dhoti: "#591016",
    sash: "#e89830",
    crown: "#f5c242",
    jewelry: "#ffd25a",
    scale: 1.06,
  },
  shiv: {
    skin: "#7b9eb3",
    dhoti: "#9e4d18",
    sash: "#3b2314",
    crown: "#2b1c17",
    jewelry: "#ffd966",
    scale: 1.04,
  },
  vishnu: {
    skin: "#337094",
    dhoti: "#ebb434",
    sash: "#8f1d14",
    crown: "#ffd24d",
    jewelry: "#ffe074",
    scale: 1.04,
  },
  mohini: {
    skin: "#e8a87c",
    dhoti: "#b81d38",
    sash: "#f5c242",
    crown: "#ffd45c",
    jewelry: "#ffe28a",
    scale: 0.98,
  },
  brahmachari: {
    skin: "#e09f67",
    dhoti: "#e38622",
    sash: "#fff4d9",
    crown: "#2e1a0f",
    jewelry: "#f5c242",
    scale: 0.90,
  },
};

const FaceFeatures: React.FC<{ expression: Expression; name: CharacterName }> = ({
  expression,
  name,
}) => {
  const isAngry = expression === "angry" || expression === "fierce";
  const isSad = expression === "sad";
  const isShocked = expression === "shocked";
  const isHappy = expression === "happy" || expression === "confident";

  return (
    <g>
      {/* Tilak / Tripundra */}
      {name === "shiv" ? (
        <g>
          <line x1={-16} y1={-32} x2={16} y2={-32} stroke="#fff8e8" strokeWidth={3} strokeLinecap="round" />
          <line x1={-14} y1={-25} x2={14} y2={-25} stroke="#fff8e8" strokeWidth={3} strokeLinecap="round" />
          <ellipse cx={0} cy={-18} rx={3.5} ry={5} fill="#ff4d2e" />
        </g>
      ) : (
        <path
          d="M-5,-38 L0,-23 L5,-38 Z"
          fill={name === "mohini" ? "#ff3b5c" : name === "vishnu" || name === "brahmachari" ? "#fff4c2" : "#ff4d2e"}
        />
      )}

      {/* Eyebrows */}
      {isAngry ? (
        <>
          <line x1={-24} y1={-19} x2={-9} y2={-13} stroke="#220f06" strokeWidth={4.5} strokeLinecap="round" />
          <line x1={24} y1={-19} x2={9} y2={-13} stroke="#220f06" strokeWidth={4.5} strokeLinecap="round" />
        </>
      ) : isSad ? (
        <>
          <line x1={-24} y1={-12} x2={-9} y2={-18} stroke="#220f06" strokeWidth={4} strokeLinecap="round" />
          <line x1={24} y1={-12} x2={9} y2={-18} stroke="#220f06" strokeWidth={4} strokeLinecap="round" />
        </>
      ) : (
        <>
          <path d="M-24,-16 Q-16,-22 -9,-16" fill="none" stroke="#220f06" strokeWidth={3.2} strokeLinecap="round" />
          <path d="M9,-16 Q16,-22 24,-16" fill="none" stroke="#220f06" strokeWidth={3.2} strokeLinecap="round" />
        </>
      )}

      {/* Eyes */}
      <circle cx={-16} cy={-5} r={isShocked ? 7 : 5.5} fill="#fff8eb" />
      <circle cx={16} cy={-5} r={isShocked ? 7 : 5.5} fill="#fff8eb" />
      <circle cx={-16} cy={-5} r={isShocked ? 3.2 : 3.5} fill="#1f0e06" />
      <circle cx={16} cy={-5} r={isShocked ? 3.2 : 3.5} fill="#1f0e06" />
      {expression === "fierce" && (
        <>
          <circle cx={-16} cy={-5} r={2} fill="#ff7324" opacity={0.85} />
          <circle cx={16} cy={-5} r={2} fill="#ff7324" opacity={0.85} />
        </>
      )}

      {/* Bhasmasur mustache */}
      {name === "bhasmasur" && (
        <path
          d="M-24,12 Q-12,5 0,11 Q12,5 24,12"
          fill="none"
          stroke="#210908"
          strokeWidth={4.5}
          strokeLinecap="round"
        />
      )}

      {/* Mouth */}
      {isHappy ? (
        <path d="M-12,18 Q0,28 12,18" fill="none" stroke={name === "mohini" ? "#8a162d" : "#361307"} strokeWidth={4} strokeLinecap="round" />
      ) : isAngry ? (
        <path d="M-12,24 Q0,16 12,24" fill="none" stroke="#361307" strokeWidth={4} strokeLinecap="round" />
      ) : isShocked ? (
        <ellipse cx={0} cy={22} rx={8} ry={10} fill="#2e0d08" />
      ) : isSad ? (
        <path d="M-11,24 Q0,19 11,24" fill="none" stroke="#361307" strokeWidth={3.5} strokeLinecap="round" />
      ) : (
        <line x1={-10} y1={20} x2={10} y2={20} stroke="#361307" strokeWidth={3.5} strokeLinecap="round" />
      )}
    </g>
  );
};

export const Character: React.FC<{
  name: CharacterName;
  pose: string;
  expression: Expression;
  glow: boolean;
  x: number;
  y: number;
  flip?: boolean;
  scaleOverride?: number;
  disableEntry?: boolean;
}> = ({
  name,
  pose,
  expression,
  glow,
  x,
  y,
  flip = false,
  scaleOverride = 1,
  disableEntry = false,
}) => {
  const frame = useCurrentFrame();
  const st = CHAR_STYLES[name];

  const entryOpacity = disableEntry
    ? 1
    : interpolate(frame, [0, 12], [0, 1], { extrapolateRight: "clamp" });
  const entryShift = disableEntry
    ? 0
    : interpolate(frame, [0, 12], [32, 0], { extrapolateRight: "clamp" });

  // Ash fade for Scene 26
  const ashFade =
    pose === "ash_fade"
      ? interpolate(frame, [0, 50, 110], [1, 0.35, 0.08], { extrapolateRight: "clamp" })
      : 1;

  const breath = Math.sin(frame * 0.11) * 4;
  const armWave = Math.sin(frame * 0.14) * 9;
  const glowPulse = 1 + 0.09 * Math.sin(frame * 0.16);

  let leftArmRot = 18 + armWave * 0.5;
  let rightArmRot = -18 - armWave * 0.5;
  let bodyTilt = 0;
  let floatY = 0;

  if (pose === "glowing_hand") {
    leftArmRot = 25;
    rightArmRot = -105 + armWave * 0.6; // raised palm glowing
  } else if (pose === "lunging_hand") {
    leftArmRot = 45;
    rightArmRot = -95 + Math.sin(frame * 0.25) * 12;
    bodyTilt = 8;
  } else if (pose === "hand_on_head") {
    leftArmRot = 30;
    rightArmRot = -162; // arm bent upward to touch own head!
  } else if (pose === "dance_pose" || pose === "dance_copy") {
    const d = Math.sin(frame * 0.22) * 28;
    leftArmRot = 115 + d;
    rightArmRot = -115 + d;
    bodyTilt = Math.sin(frame * 0.11) * 6;
    floatY = -Math.abs(Math.sin(frame * 0.22)) * 10;
  } else if (pose === "blessing") {
    leftArmRot = 22;
    rightArmRot = -125; // Abhaya blessing mudra
  } else if (pose === "retreating") {
    leftArmRot = 55 + Math.sin(frame * 0.35) * 18;
    rightArmRot = -55 - Math.sin(frame * 0.35) * 18;
    bodyTilt = 10;
    floatY = -Math.abs(Math.sin(frame * 0.3)) * 12;
  } else if (pose === "meditating" || pose === "praying" || pose === "namaste") {
    leftArmRot = -42;
    rightArmRot = 42;
  } else if (pose === "pointing") {
    leftArmRot = 16;
    rightArmRot = -92 + armWave * 0.4;
  } else if (pose === "thinking") {
    leftArmRot = 24;
    rightArmRot = -135;
  } else if (pose === "heroic") {
    leftArmRot = 48;
    rightArmRot = -65;
  }

  const hasGlowingPalm =
    name === "bhasmasur" &&
    (pose === "glowing_hand" || pose === "lunging_hand" || pose === "hand_on_head");

  const totalScale = st.scale * scaleOverride;

  return (
    <g
      opacity={entryOpacity * ashFade}
      transform={`translate(${x}, ${y + entryShift + floatY + breath}) scale(${flip ? -totalScale : totalScale}, ${totalScale}) rotate(${bodyTilt})`}
    >
      {glow && (
        <>
          <defs>
            <radialGradient id={`glow-${name}`} cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor={name === "shiv" || name === "vishnu" ? "#7ef2dc" : "#ffd75e"} stopOpacity="0.6" />
              <stop offset="55%" stopColor={name === "shiv" || name === "vishnu" ? "#3b82f6" : "#f59e0b"} stopOpacity="0.22" />
              <stop offset="100%" stopColor="#f59e0b" stopOpacity="0" />
            </radialGradient>
          </defs>
          <circle cx={0} cy={-40} r={235 * glowPulse} fill={`url(#glow-${name})`} />
        </>
      )}

      {/* Legs */}
      <g transform="translate(-28, 88)">
        <rect x={-15} y={0} width={30} height={115} rx={14} fill={st.skin} />
        <rect x={-18} y={102} width={36} height={18} rx={8} fill={st.jewelry} />
      </g>
      <g transform="translate(28, 88)">
        <rect x={-15} y={0} width={30} height={115} rx={14} fill={st.skin} />
        <rect x={-18} y={102} width={36} height={18} rx={8} fill={st.jewelry} />
      </g>

      {/* Left Arm */}
      <g transform={`translate(-56, -30) rotate(${leftArmRot})`}>
        <rect x={-14} y={0} width={28} height={105} rx={14} fill={st.skin} />
        <circle cx={0} cy={104} r={16} fill={st.skin} />
        <rect x={-16} y={78} width={32} height={12} rx={5} fill={st.jewelry} />
        {/* Shiv's Trishul */}
        {name === "shiv" && (
          <g transform="translate(0, 100) rotate(-20)">
            <rect x={-4} y={-140} width={8} height={240} rx={4} fill="#d4a24c" />
            <path d="M-24,-140 Q-24,-175 0,-185 Q24,-175 24,-140" fill="none" stroke="#ffd25a" strokeWidth={7} strokeLinecap="round" />
            <line x1={0} y1={-140} x2={0} y2={-198} stroke="#ffd25a" strokeWidth={7} strokeLinecap="round" />
          </g>
        )}
      </g>

      {/* Mohini back hair layer (behind torso & head) */}
      {name === "mohini" && (
        <path
          d="M-62,-118 Q-78,-40 -54,18 L54,18 Q78,-40 62,-118 Q48,-174 0,-174 Q-48,-174 -62,-118 Z"
          fill="#24110c"
        />
      )}

      {/* Torso + Dhoti / Saree */}
      <path d="M-56,-48 L56,-48 L44,82 L-44,82 Z" fill={st.skin} stroke="#2a1106" strokeWidth={3} />
      {name === "mohini" ? (
        <path d="M-48,38 L48,38 L66,142 L-66,142 Z" fill={st.dhoti} stroke="#2a1106" strokeWidth={3} />
      ) : (
        <path d="M-47,42 L47,42 L56,118 L6,118 L0,76 L-6,118 L-56,118 Z" fill={st.dhoti} stroke="#2a1106" strokeWidth={3} />
      )}
      <rect x={-48} y={36} width={96} height={16} rx={6} fill={st.sash} stroke="#2a1106" strokeWidth={2} />

      {/* Mohini golden blouse / pallu */}
      {name === "mohini" && (
        <path d="M-52,-46 L52,-46 L34,38 L-34,38 Z" fill="#8f142a" stroke="#ffd25a" strokeWidth={2.5} />
      )}
      {/* Brahmachari Janeu */}
      {name === "brahmachari" && (
        <line x1={-40} y1={-46} x2={34} y2={42} stroke="#fff4d9" strokeWidth={6} />
      )}
      {/* Necklace */}
      <path d="M-34,-40 Q0,-8 34,-40" fill="none" stroke={st.jewelry} strokeWidth={8} strokeLinecap="round" />

      {/* Right Arm + Glowing Boon Hand */}
      <g transform={`translate(56, -30) rotate(${rightArmRot})`}>
        <rect x={-14} y={0} width={28} height={105} rx={14} fill={st.skin} />
        <circle cx={0} cy={104} r={16} fill={hasGlowingPalm ? "#ffae38" : st.skin} />
        <rect x={-16} y={78} width={32} height={12} rx={5} fill={st.jewelry} />
        {hasGlowingPalm && (
          <g transform="translate(0, 108)">
            <circle cx={0} cy={0} r={34 * glowPulse} fill="#ff731c" opacity={0.45} />
            <circle cx={0} cy={0} r={20 * glowPulse} fill="#ffe066" opacity={0.85} />
          </g>
        )}
      </g>

      {/* Head */}
      <g transform="translate(0, -108)">
        {name === "mohini" && (
          <g>
            <circle cx={-60} cy={18} r={9} fill="#ffd25a" />
            <circle cx={60} cy={18} r={9} fill="#ffd25a" />
          </g>
        )}
        <circle cx={-56} cy={2} r={16} fill={st.skin} stroke="#2a1106" strokeWidth={2.5} />
        <circle cx={56} cy={2} r={16} fill={st.skin} stroke="#2a1106" strokeWidth={2.5} />
        <circle cx={0} cy={0} r={58} fill={st.skin} stroke="#2a1106" strokeWidth={3} />

        {/* Bhasmasur curved horns */}
        {name === "bhasmasur" && (
          <>
            <path d="M-40,-38 Q-72,-78 -52,-102 Q-40,-72 -25,-48 Z" fill="#e6c48a" stroke="#2a1106" strokeWidth={2.5} />
            <path d="M40,-38 Q72,-78 52,-102 Q40,-72 25,-48 Z" fill="#e6c48a" stroke="#2a1106" strokeWidth={2.5} />
          </>
        )}

        {/* Shiv Jata (hair bun) + Crescent Moon */}
        {name === "shiv" && (
          <g transform="translate(0, -56)">
            <circle cx={0} cy={-8} r={28} fill="#261915" />
            <path d="M12,-24 A14,14 0 1,1 -6,-8 A10,10 0 1,0 12,-24 Z" fill="#fff7d6" />
          </g>
        )}

        {/* Brahmachari Shikha */}
        {name === "brahmachari" && (
          <g transform="translate(0, -54)">
            <circle cx={0} cy={-4} r={16} fill="#261915" />
          </g>
        )}

        {/* Crown for Vishnu, Mohini, Bhasmasur */}
        {(name === "vishnu" || name === "mohini" || name === "bhasmasur") && (
          <g transform="translate(0, -48)">
            <path
              d="M-38,10 L-28,-28 L-10,-10 L0,-38 L10,-10 L28,-28 L38,10 Z"
              fill={st.crown}
              stroke="#472804"
              strokeWidth={3}
            />
            <circle cx={0} cy={-10} r={6} fill="#5ee0c8" />
          </g>
        )}

        <FaceFeatures expression={expression} name={name} />
      </g>
    </g>
  );
};
