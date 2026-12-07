import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { ensureNotoSansDevanagariLoaded } from "../fonts";
import { WordTiming } from "../types";

const fontFamily = ensureNotoSansDevanagariLoaded();

export const TypewriterText: React.FC<{
  narration: string;
  wordTimings?: WordTiming[];
  highlightWords: string[];
  isHook?: boolean;
}> = ({ narration, wordTimings, highlightWords, isHook = false }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const currentSec = frame / fps;

  const words = React.useMemo(() => {
    if (wordTimings && wordTimings.length > 0) return wordTimings;
    return narration.split(" ").map((w, i) => ({
      word: w,
      start: i * 0.28,
      end: (i + 1) * 0.28,
    }));
  }, [narration, wordTimings]);

  const isHighlighted = (idx: number): "gold" | "teal" | null => {
    const cleanWord = words[idx].word.replace(/[।,.\?!\-]/g, "");
    for (let hIdx = 0; hIdx < highlightWords.length; hIdx++) {
      const phraseTokens = highlightWords[hIdx].split(" ");
      for (const pt of phraseTokens) {
        if (cleanWord.includes(pt) || pt.includes(cleanWord)) {
          return hIdx % 2 === 0 ? "teal" : "gold";
        }
      }
    }
    return null;
  };

  return (
    <div
      style={{
        position: "absolute",
        top: isHook ? 345 : 215,
        left: 64,
        right: 64,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          fontFamily,
          fontWeight: 700,
          fontSize: isHook ? 42 : 38,
          lineHeight: 1.45,
          textAlign: "center",
          color: "#fff4de",
          background: "rgba(25, 11, 4, 0.72)",
          padding: "16px 26px",
          borderRadius: 18,
          border: "1px solid rgba(212, 162, 76, 0.30)",
          boxShadow: "0 10px 30px rgba(0,0,0,0.45)",
          maxWidth: 940,
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          gap: "0 11px",
        }}
      >
        {words.map((wt, i) => {
          const visible = currentSec >= wt.start - 0.04;
          const hl = isHighlighted(i);
          const color =
            hl === "teal" ? "#5ee0c8" : hl === "gold" ? "#f6c953" : "#fff4de";
          return (
            <span
              key={i}
              style={{
                color,
                opacity: visible ? 1 : 0.28,
                textShadow: hl
                  ? `0 0 14px ${hl === "teal" ? "rgba(94,224,200,0.45)" : "rgba(246,201,83,0.45)"}`
                  : "0 2px 6px rgba(0,0,0,0.8)",
              }}
            >
              {wt.word}
            </span>
          );
        })}
      </div>
    </div>
  );
};
