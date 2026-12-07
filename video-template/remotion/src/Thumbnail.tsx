import React from "react";
import { AbsoluteFill } from "remotion";
import { ensureNotoSansDevanagariLoaded } from "./fonts";
import { Background } from "./components/Background";
import { Character } from "./components/Character";
import { ScenePropsLayer } from "./components/Props";

const fontFamily = ensureNotoSansDevanagariLoaded();

export const Thumbnail1: React.FC = () => {
  return (
    <AbsoluteFill>
      <Background mood="battle" />
      <ScenePropsLayer prop="boon_aura" />
      <svg width="1080" height="1920" viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0 }}>
        <Character name="bhasmasur" pose="glowing_hand" expression="fierce" glow={true} x={300} y={1150} scaleOverride={1.25} disableEntry={true} />
        <Character name="shiv" pose="blessing" expression="neutral" glow={true} x={780} y={1150} flip={true} scaleOverride={1.25} disableEntry={true} />
      </svg>
      <div style={{ position: "absolute", top: 215, left: 60, right: 60, textAlign: "center" }}>
        <div
          style={{
            fontFamily,
            fontWeight: 800,
            fontSize: 108,
            lineHeight: 1.2,
            color: "#5ee0c8",
            textShadow: "0 6px 28px rgba(94,224,200,0.55), 0 6px 14px rgba(0,0,0,0.95)",
          }}
        >
          भस्मासुर
        </div>
        <div
          style={{
            fontFamily,
            fontWeight: 800,
            fontSize: 54,
            color: "#ffd25a",
            marginTop: 14,
            textShadow: "0 4px 16px rgba(0,0,0,0.95)",
          }}
        >
          अंत में राख कौन हुआ?
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const Thumbnail2: React.FC = () => {
  return (
    <AbsoluteFill>
      <Background mood="fire" />
      <ScenePropsLayer prop="vs_split" />
      <svg width="1080" height="1920" viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0 }}>
        <Character name="bhasmasur" pose="hand_on_head" expression="shocked" glow={true} x={295} y={1160} scaleOverride={1.22} disableEntry={true} />
        <Character name="mohini" pose="dance_pose" expression="confident" glow={true} x={785} y={1160} flip={true} scaleOverride={1.22} disableEntry={true} />
      </svg>
      <div style={{ position: "absolute", top: 215, left: 60, right: 60, textAlign: "center" }}>
        <div
          style={{
            fontFamily,
            fontWeight: 800,
            fontSize: 92,
            lineHeight: 1.2,
            color: "#ffd25a",
            textShadow: "0 6px 28px rgba(255,210,90,0.45), 0 6px 14px rgba(0,0,0,0.95)",
          }}
        >
          भस्मासुर और मोहिनी
        </div>
        <div
          style={{
            fontFamily,
            fontWeight: 800,
            fontSize: 48,
            color: "#5ee0c8",
            marginTop: 14,
            textShadow: "0 4px 16px rgba(0,0,0,0.95)",
          }}
        >
          एक वरदान, एक छल, एक ट्विस्ट!
        </div>
      </div>
    </AbsoluteFill>
  );
};
